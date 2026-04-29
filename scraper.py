import math
import re
import asyncio
from datetime import datetime
from typing import Any

from playwright.async_api import Page, Response

from browser_init import new_stealth_page, human_scroll, jitter
from config import (
    MAX_RESTAURANTS_PER_AREA, MAX_DISHES_PER_RESTAURANT,
    MIN_DISH_RATING, MAX_REST_RATING, MIN_DISH_VOTES,
    PRICE_BUDGET_MAX, PRICE_MID_MAX,
    W_RATING, W_VOTES, W_SENTIMENT, W_BESTSELLER,
    zomato_area_url, swiggy_area_url, RETRIES,
)

SKIP_DISH_WORDS = {
    "log in", "home", "open now", "order now", "dining offers",
    "pre-book offer", "exclusive offer", "flat", "bank offer",
    "average cost", "people say", "promoted", "for two",
    "off up to", "solitaire", "credit card", "overview",
    "photos", "reviews", "menu", "similar", "you may also like",
    "takeaway", "delivery", "dine-out", "nightlife", "premium",
}


async def goto_with_retry(page: Page, url: str, wait: str = "domcontentloaded"):
    backoff = 1.4
    for attempt in range(1, RETRIES + 1):
        try:
            await page.goto(url, wait_until=wait, timeout=90_000)
            return
        except Exception as e:
            msg = str(e)
            print(f"  [RETRY {attempt}] {msg[:80]}")
            if attempt == RETRIES:
                raise
            await jitter(backoff, backoff + 1.5)
            backoff = min(backoff * 1.7, 8.0)




async def _extract_ldjson_restaurant(page) -> dict:
    """
    Zomato restaurant pages mein LD+JSON schema hota hai.
    Isse restaurant_rating, votes, cuisine, price_for_two milta hai — RELIABLY.
    """
    try:
        blobs = await page.eval_on_selector_all(
            'script[type="application/ld+json"]',
            "els => els.map(e => e.textContent || '')"
        )
        import json as _json
        for blob in blobs:
            try:
                d = _json.loads(blob)
                if isinstance(d, dict) and d.get('@type') == 'Restaurant':
                    agg = d.get('aggregateRating', {})
                    price_str = d.get('priceRange', '')
                    import re as _re
                    price_match = _re.search(r'[₹Rs]+\s*([\d,]+)', price_str)
                    price_for_two = int(price_match.group(1).replace(',','')) if price_match else None
                    return {
                        'name':          d.get('name'),
                        'rating':        _as_float(agg.get('ratingValue')),
                        'votes':         _as_int(agg.get('ratingCount')),
                        'cuisine':       d.get('servesCuisine', ''),
                        'price_for_two': price_for_two,
                        'address':       (d.get('address') or {}).get('streetAddress', ''),
                        'telephone':     d.get('telephone', ''),
                        'image':         d.get('image', ''),
                    }
            except Exception:
                continue
    except Exception:
        pass
    return {}

async def discover_restaurants(context, area: str, platform: str) -> list[dict]:
    if platform != "zomato":
        return []

    url = "https://www.zomato.com/dehradun"
    page = await new_stealth_page(context)

    print(f"\n [SEARCH] Base URL: {url}")

    try:
        await goto_with_retry(page, url)

        async with page.expect_response(
            lambda r: "webroutes/search/home" in r.url and "json" in r.headers.get("content-type", "")
        ) as resp_info:

            # ✅ Force JSON call by clicking a filter
            print(" [ACTION] Clicking filter to trigger API...")
            await page.locator("text=Pure Veg").first.click(timeout=10000)

        response = await resp_info.value
        data = await response.json()

    except Exception as e:
        print(" [SEARCH ERROR] Could not capture search JSON")
        await page.close()
        return []

    await page.close()

    restaurants = []

    sections = data.get("sections", {})
    results = sections.get("SECTION_SEARCH_RESULT", [])

    for item in results:
        if item.get("type") != "restaurant":
            continue

        info = item.get("info", {})

        locality = (info.get("locality") or {}).get("name", "").lower()
        if area.replace("-", " ") not in locality:
            continue

        rating_data = info.get("rating", {})

        name = info.get("name")
        rest_id = info.get("resId")

        rating = None
        try:
            rating = float(rating_data.get("aggregate_rating"))
        except:
            pass

        if not name or not rest_id:
            continue

        slug = name.lower().replace(" ", "-")
        full_url = f"https://www.zomato.com/dehradun/{slug}/info"

        restaurants.append({
            "platform": "zomato",
            "name": name,
            "restaurant_rating": rating,
            "area": area,
            "city": "dehradun",
            "url": full_url,
            "order_url": full_url.replace("/info", "/order"),
            "restaurant_id": rest_id,
        })

    print(f" [SEARCH] {len(restaurants)} restaurants found for {area} via JSON")

    return restaurants[:MAX_RESTAURANTS_PER_AREA]


async def extract_dishes(context, restaurant: dict) -> list[dict]:
    platform = restaurant["platform"]
    page = await new_stealth_page(context)
    payloads = []
    dishes = []  # Initialize dishes list

    # Extract restaurant_id from URL if available
    rest_id = _extract_rest_id_from_url(restaurant.get("url", "")) or _extract_rest_id_from_url(restaurant.get("order_url", ""))

    async def capture(resp: Response):
        try:
            url = resp.url
            content_type = resp.headers.get("content-type", "")

            # For Zomato: capture menu/dish APIs
            if platform == "zomato":
                # Capture API responses that might contain menu data
                if "json" not in content_type or "zomato.com" not in url:
                    return
                # Skip auth/login endpoints
                if any(skip in url for skip in ["login", "auth", "account", "user", "profile", "payment"]):
                    return

                data = await resp.json()
                if not isinstance(data, dict):
                    return
                
                # Look for menu data in various possible API response keys
                payload_keys = set(data.keys())
                menu_indicators = {"menu", "restaurants", "dishes", "items", "food", "sections", "categories", 
                                  "menus", "menuItems", "restaurantMenu", "data", "sections_data"}
                
                if payload_keys & menu_indicators:
                    print(f"      [API CAPTURED] Keys: {sorted(list(payload_keys)[:8])}")
                    payloads.append(data)

            elif platform == "swiggy":
                if "/dapi/menu" not in url or "json" not in content_type:
                    return
                data = await resp.json()
                if isinstance(data, dict):
                    print(f"      [CAPTURED] Swiggy menu")
                    payloads.append(data)
        except Exception as e:
            pass

    page.on("response", capture)

    try:
        print(f"    [MENU] {restaurant['name']}")
        # Always use /order URL — it has the menu
        base_url = restaurant.get("url", "").rstrip("/")
        if base_url.endswith("/info"):
            base_url = base_url[:-5]  # remove /info
        order_url = base_url.rstrip("/") + "/order"
        menu_url = order_url
        print(f"      [URL] {menu_url}")

        # Try to load the page
        try:
            await goto_with_retry(page, menu_url, wait="networkidle")
           
        except:
            try:
                await goto_with_retry(page, menu_url, wait="domcontentloaded")
                await page.reload(wait_until="networkidle")
            except:
                print(f"    [LOAD FAILED] Could not load page")
                await page.close()
                return []
        
        await jitter(0.5, 1)

        # Extract restaurant metadata from LD+JSON (runs after page loaded)
        try:
            ld_data = await _extract_ldjson_restaurant(page)
            if ld_data:
                if ld_data.get('rating') and not restaurant.get('restaurant_rating'):
                    restaurant['restaurant_rating'] = ld_data['rating']
                if ld_data.get('price_for_two'):
                    restaurant['price_for_two'] = ld_data['price_for_two']
                    print(f"    [LDJSON] rest_rating:{restaurant.get('restaurant_rating')} price_for_two:{ld_data['price_for_two']}")
        except Exception:
            pass

        # Multiple aggressive scrolling passes to load all content
        await human_scroll(page, cycles=8)
        await jitter(1, 2)
        
        # Try to extract menu items from the page using advanced JavaScript
        menu_items_js = await page.evaluate("""() => {
            let items = [];
            let bodyZone = document.body.innerText || '';
            let lines = bodyZone.split('\\n');
            let seen = new Set();
            
            const skipWords = ['log in', 'home', 'open now', 'order now', 'dining offers',
                               'pre-book', 'exclusive offer', 'flat', 'bank offer',
                               'average cost', 'promoted', 'for two', 'off up to', 'similar',
                               'you may also like', 'takeaway', 'delivery', 'dine-out', 'nightlife',
                               'subtotal', 'total', 'your order', 'checkout', 'continue', 'payment',
                               'address', 'time', 'ratings', 'reviews', 'photos', 'call', 'directions'];
            
            // Process each line looking for dishes
            for (let i = 0; i < lines.length; i++) {
                let line = lines[i].trim();
                if (!line || line.length < 5 || line.length > 150) continue;
                
                // Look for lines with prices (₹ symbol)
                let priceMatch = line.match(/₹\\s*([0-9,]+)/);
                if (!priceMatch) continue;
                
                // Extract dish name (part before the price)
                let dishName = line.split('₹')[0].trim();
                if (dishName.length < 3 || dishName.length > 120) continue;
                
                // Skip if contains skip words
                let lowerDish = dishName.toLowerCase();
                if (skipWords.some(skip => lowerDish.includes(skip))) continue;
                
                // Must have letters
                if (!/[a-zA-Z]{3,}/.test(dishName)) continue;
                
                // Skip if mostly symbols/numbers
                if (/^[0-9%₹\\s\\-()]*$/.test(dishName)) continue;
                
                // Try to extract rating if present (4.5★ or similar)
                let nextLine = i + 1 < lines.length ? lines[i + 1].trim() : '';
                let rating = null;
                let ratingMatch = line.match(/([1-5]\\.[0-9]|[1-5])\\s*(?:★|⭐|out of 5)?/) || 
                                 nextLine.match(/([1-5]\\.[0-9]|[1-5])\\s*(?:★|⭐)?/);
                if (ratingMatch) rating = parseFloat(ratingMatch[1]);
                
                let key = lowerDish;
                if (!seen.has(key)) {
                    items.push({
                        name: dishName, 
                        price: priceMatch[1],
                        rating: rating
                    });
                    seen.add(key);
                    if (items.length >= 300) break;
                }
            }
            
            // Also look for structured menu data in page elements
            let menuElements = document.querySelectorAll('[class*="menu"], [data-testid*="menu"], [class*="dish"], [class*="item"]');
            let elementCount = menuElements.length;
            
            return {
                items: items,
                element_count: elementCount,
                page_text_length: bodyZone.length
            };
        }""")
        
        if isinstance(menu_items_js, dict) and menu_items_js.get('items'):
            items_list = menu_items_js['items']
            print(f"      [JS EXTRACTION] Found {len(items_list)} potential menu items")
            # Parse the extracted items
            for item in items_list:
                if isinstance(item, dict) and 'name' in item:
                    # Include rating if found
                    dish_rating = item.get('rating')
                    dishes.append(_build_dish(
                        restaurant, item.get('name', ''), f"₹{item.get('price', '')}", 
                        dish_rating, None, False
                    ))
        else:
            print(f"      [JS EXTRACTION] No items found")
        
        # Scroll page to potentially trigger API calls
        await human_scroll(page, cycles=3)
        await jitter(0.8, 1.5)
        
    except Exception as e:
        print(f"    [MENU ERROR] {e}")
    finally:
        page.remove_listener("response", capture)

    # ── API payloads first ────────────────────────────────────────
    if not dishes and payloads:
        dishes = _parse_zomato_api(payloads, restaurant) if platform == "zomato" else _parse_swiggy_api(payloads, restaurant)

    # ── Text-based extraction (works even without ₹ prices) ───────
    if not dishes:
        dishes = await _text_fallback(page, restaurant)

    await page.close()
    print(f"    [MENU] {len(dishes)} dishes found")
    return _dedupe(dishes)[:MAX_DISHES_PER_RESTAURANT]


def _extract_rest_id_from_url(url: str) -> str:
    """Extract restaurant ID from Zomato URL"""
    # Zomato URLs may contain res_id or similar patterns
    match = re.search(r'res(?:taurant)?[_-]?id[=_](\d+)', url, re.IGNORECASE)
    if match:
        return match.group(1)
    # Try to extract from URL path
    parts = url.split('/')
    for i, part in enumerate(parts):
        if part in ['order', 'info', 'details'] and i > 0:
            # The restaurant slug might be in previous positions
            return None
    return None


def _parse_zomato_api(payloads, restaurant):
    rows = []
    for idx, payload in enumerate(payloads):
        # Debug: show structure of captured payloads
        if idx == 0:
            keys = list(payload.keys()) if isinstance(payload, dict) else []
            print(f"      [PAYLOAD-0] Keys: {keys}")

        for item in _deep_find(payload, ["menu", "items", "dishes", "products"]):
            name = _pick(item, ["name", "dish_name", "title"])
            if not name:
                continue
            rows.append(_build_dish(
                restaurant, str(name),
                _pick(item, ["price", "display_price", "default_price"]),
                _as_float(_pick(item, ["rating", "rating_value", "aggregate_rating"])),
                _as_int(_pick(item, ["rating_count", "ratings_count", "votes"])),
                bool(_pick(item, ["is_bestseller", "isBestSeller", "bestseller_tag"])),
            ))
    return _dedupe(rows)


def _parse_swiggy_api(payloads, restaurant):
    rows = []
    for payload in payloads:
        for item in _deep_find(payload, ["itemCards", "item_cards", "items"]):
            info = item.get("card", {}).get("info", {}) if isinstance(item, dict) else {}
            src = info if info else item
            name = _pick(src, ["name"])
            if not name:
                continue
            agg = (src.get("ratings", {}) or {}).get("aggregatedRating", {})
            rows.append(_build_dish(
                restaurant, str(name),
                _pick(src, ["price", "defaultPrice", "finalPrice"]),
                _as_float(_pick(agg, ["rating", "ratingValue"])),
                _as_int(_pick(agg, ["ratingsCount", "ratingCount"])),
                bool(_pick(src, ["isBestseller", "isBestSeller"])),
            ))
    return _dedupe(rows)




async def _text_fallback(page, restaurant: dict) -> list[dict]:
    """
    Extract dish names from page text.
    Zomato desktop shows menu names but NOT prices (mobile-only ordering).
    Strategy: 
      - Get full page text
      - Skip all navigation/UI elements
      - Extract lines that look like dish names
      - Use price_for_two/4 as price estimate
    """
    import re as _re

    # Strong junk filter — everything that is NOT a dish name
    JUNK_EXACT = {
        # Navigation
        'log in', 'sign up', 'home', 'india', 'dehradun', 'ballupur',
        'jakhan', 'rajpur', 'race course', 'hathibarkala', 'malsi',
        'chukkuwala', 'salwala', 'dharampur', 'rajpur road',
        # UI
        'order online', 'overview', 'reviews', 'photos', 'menu', 'book a table',
        'view gallery', 'direction', 'share', 'open now', 'closed',
        'search within menu', 'live track your order', 'download the app',
        'online ordering is only supported on the mobile app',
        'dining ratings', 'delivery ratings', 'dining out', 'order food',
        'add to cart', 'customise', 'customize', 'bestseller', 'pure veg',
        'must try', 'people liked', 'top picks', 'recommended',
        'veg only', 'read more', 'show more', 'see more', 'view all',
        'sort', 'filter', 'save', 'follow', 'write a review',
        'north indian', 'chinese', 'continental', 'fast food', 'beverages',
        'desserts', 'healthy food', 'oriental', 'mughlai', 'italian',
        'street food', 'cafe', 'bakery', 'seafood', 'pizza',
        # Status
        'open', 'closed', 'today', 'tomorrow', 'delivery', 'takeaway',
        'dine-out', 'nightlife', 'dining', 'premium',
    }

    JUNK_STARTS = (
        'log ', 'sign ', '+91', '+1 m', 'http', 'www.',
        '/', 'india /', 'dehradun /', 'open now',
        '₹', 'rs.', 'rs ', '© ', 'copyright',
    )

    JUNK_PATTERNS = [
        r'^\d+$',                    # pure number: 710, 554
        r'^\d+\.\d+$',              # rating: 4.3, 3.7
        r'^\d+\s*(min|km|m)$',      # 38 min, 5 km
        r'^\[.+\]$',                # [6 Pieces], [10 Inch]
        r'^.+\(\d+\)$',             # Category (10), Rice Bowls (25)
        r'^\+\d',                   # phone numbers
        r'^[A-Z][A-Z\s&/]+$',       # ALL CAPS SECTION HEADERS
        r'^\d{1,2}(am|pm)',         # 11am, 3pm
        r'^\d+\s*(ratings?|reviews?|votes?)',  # 710 ratings
        r'^lic\.',                  # Lic. No.
    ]

    try:
        body_text = await page.evaluate("() => document.body.innerText || ''")
    except Exception:
        return []

    all_lines = [l.strip() for l in body_text.splitlines() if l.strip()]
    
    # Find where menu actually starts (after navigation)
    menu_start = 0
    menu_keywords = {
        'rice bowls', 'starters', 'main course', 'breads', 'beverages',
        'desserts', 'soups', 'salads', 'snacks', 'pizza', 'burgers',
        'chinese', 'continental', 'combos', 'sizzlers', 'appetizers',
        'biryani', 'kebabs', 'curries', 'dal', 'paneer dishes',
    }
    for i, line in enumerate(all_lines):
        if any(kw in line.lower() for kw in menu_keywords) and i > 10:
            menu_start = max(0, i - 2)
            break

    price_for_two = restaurant.get('price_for_two')
    avg_price = int(price_for_two / 4) if price_for_two else None

    dishes = []
    seen = set()
    restaurant_name_lower = restaurant.get('name', '').lower()

    for i, line in enumerate(all_lines[menu_start:], start=menu_start):
        low = line.lower().strip()

        # Exact junk match
        if low in JUNK_EXACT:
            continue

        # Starts with junk
        if any(low.startswith(s) for s in JUNK_STARTS):
            continue

        # Regex junk patterns
        if any(_re.match(p, line, _re.IGNORECASE) for p in JUNK_PATTERNS):
            continue

        # Length filter
        if len(line) < 4 or len(line) > 85:
            continue

        # Must contain real words (min 3 consecutive letters)
        if not _re.search(r'[a-zA-Z]{3}', line):
            continue

        # Skip if same as restaurant name
        if low == restaurant_name_lower or low in restaurant_name_lower:
            continue

        # Skip if it's an address (has numbers + road/street/floor)
        if _re.search(r'\d.*(?:floor|road|street|near|behind|opposite|sector|block)', low):
            continue

        # Skip phone/contact lines
        if _re.search(r'\d{7,}', line):
            continue

        # Skip if contains only the area name
        area = restaurant.get('area', '').replace('-', ' ').lower()
        if low == area or low == area.replace(' ', ''):
            continue

        if low in seen:
            continue
        seen.add(low)

        # Bestseller detection
        prev = all_lines[i-1].lower() if i > 0 else ''
        nxt  = all_lines[i+1].lower() if i < len(all_lines)-1 else ''
        is_bs = 'bestseller' in prev or 'bestseller' in nxt

        # Description = next line if long enough
        desc = ''
        if i < len(all_lines) - 1:
            next_line = all_lines[i+1]
            if len(next_line) > 25 and not next_line.lower() in JUNK_EXACT:
                desc = next_line[:200]

        # NLP sentiment
        sentiment = 0.0
        if desc:
            try:
                from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
                _v = SentimentIntensityAnalyzer()
                sentiment = _v.polarity_scores(desc)['compound']
            except Exception:
                pass

        d = _build_dish(restaurant, line, avg_price, None, None, is_bs)
        d['sentiment_score'] = round(sentiment, 4)
        d['sentiment_label'] = ('positive' if sentiment > 0.05
                                else 'negative' if sentiment < -0.05
                                else 'neutral')
        dishes.append(d)

    print(f"      [TEXT FALLBACK] {len(dishes)} dishes extracted")
    return dishes

async def _dom_fallback(page: Page, restaurant: dict) -> list[dict]:
    rows = []

    # Try JS extraction first with multiple attempts (most reliable)
    try:
        window_data = await page.evaluate("""() => {
            let menu = [];
            let bodyZone = document.body.innerText || document.body.textContent || '';
            let lines = bodyZone.split('\\n');
            let seen = new Set();

            // Words that indicate non-dishes
            const skipWords = ['off', 'flat', 'discount', 'coupon', 'offer', 'deal', 'exclusive',
                               'save', 'get', 'surprise', 'subtotal', 'total', 'your order',
                               'delivery', 'dine', 'login', 'account', 'for two', 'approx',
                               'am', 'pm', 'midnight', 'morning', 'afternoon', 'evening', 'reviews',
                               'rating', 'photos', 'call', 'directions', 'address', 'phone'];

            for (let i = 0; i < lines.length; i++) {
                let line = lines[i].trim();
                if (!line || line.length < 5 || line.length > 200) continue;

                let priceMatch = line.match(/₹([0-9,]+)/);
                if (!priceMatch) continue;

                let nameText = line.split('₹')[0].trim();
                if (!nameText || nameText.length < 3 || nameText.length > 100) continue;

                // AGGRESSIVE: Skip if ANY skip word is contained
                let lowerName = nameText.toLowerCase();
                if (skipWords.some(word => lowerName.includes(word))) continue;

                // Must have letters
                let letterCount = (nameText.match(/[a-zA-Z]/g) || []).length;
                if (letterCount < 3) continue;

                // Skip if mostly numbers/symbols
                if (/^[0-9%₹\\s\\-()]*$/.test(nameText)) continue;
                
                // Skip if too many special characters
                if ((nameText.match(/[^a-zA-Z0-9\\s&\\-]/g) || []).length > 3) continue;

                let key = nameText.toLowerCase();
                if (!seen.has(key)) {
                    // Try to find rating in same line or next line
                    let rating = null;
                    let nextLine = i + 1 < lines.length ? lines[i + 1] : '';
                    let ratingMatch = line.match(/([1-5]\\.[0-9])/) || nextLine.match(/([1-5]\\.[0-9])/);
                    if (ratingMatch) rating = parseFloat(ratingMatch[1]);
                    
                    menu.push({
                        name: nameText, 
                        price: priceMatch[1],
                        rating: rating
                    });
                    seen.add(key);
                    if (menu.length >= 150) break;
                }
            }
            return menu;
        }""")
        if isinstance(window_data, list) and len(window_data) > 0:
            print(f"      [JS] Extracted {len(window_data)} items from page text")
            for item in window_data:
                if isinstance(item, dict) and 'name' in item:
                    rows.append(_build_dish(
                        restaurant, item.get('name', ''), f"₹{item.get('price', '')}", 
                        item.get('rating'), None, False
                    ))
            if rows:
                return _dedupe(rows)
    except Exception as e:
        pass

    # Fallback to DOM parsing with better filtering
    try:
        nodes = page.locator("div:has-text('₹')")
        count = min(await nodes.count(), 500)

        for i in range(count):
            text = (await nodes.nth(i).inner_text()).strip()
            if not text or len(text) < 5 or len(text) > 300:
                continue

            # Skip order summary boxes and navigation
            if any(x in text for x in ["Your Order", "Subtotal", "Continue", "Total", "Payment", "Delivery", "Pickup", "Address"]):
                continue

            # Extract price: ₹30–₹2000 range
            pm = re.search(r"₹\s?(\d{1,4})(?![,\d])", text)
            if not pm:
                continue
            price_val = int(pm.group(1))
            if price_val < 20 or price_val > 3000:
                continue

            # Dish name is first line
            dish_name = text.split("\n")[0].strip()
            if len(dish_name) < 3 or len(dish_name) > 100:
                continue

            # Skip non-dish patterns
            if any(skip in dish_name.lower() for skip in SKIP_DISH_WORDS):
                continue
            if re.match(r"^[\d%₹\s\+\-]+$", dish_name):
                continue

            # Try to extract rating if available
            rating_match = re.search(r"([1-5]\.[0-9])\s*(?:★|⭐)?", text)
            rating = _as_float(rating_match.group(1)) if rating_match else None
            
            # Try to extract votes/count
            votes_match = re.search(r"(\d+)\s*(?:votes?|ratings?|reviews?)", text, re.IGNORECASE)
            votes = _as_int(votes_match.group(1)) if votes_match else None

            rows.append(_build_dish(
                restaurant, dish_name, pm.group(0),
                rating,
                votes,
                bool(re.search(r"best\s*seller", text, re.IGNORECASE)),
            ))
    except Exception:
        pass

    return _dedupe(rows)


def _build_dish(restaurant, dish_name, price_raw, dish_rating, dish_votes, is_bestseller) -> dict:
    # Handle price: int, float, string, or None
    if isinstance(price_raw, (int, float)) and not (price_raw != price_raw):  # not NaN
        price_int = int(price_raw) if price_raw else None
    elif price_raw is not None:
        price_int = _price_to_int(_format_price(price_raw))
    else:
        price_int = None
    rest_rating   = restaurant.get("restaurant_rating")
    price_for_two = restaurant.get("price_for_two")
    is_veg_infer  = _infer_veg_from_name(dish_name) if dish_name else None

    # Hidden gem: low-rated restaurant + bestseller OR dish_rating high
    is_hidden_gem = False
    if rest_rating is not None:
        if rest_rating < MAX_REST_RATING:
            if is_bestseller:
                is_hidden_gem = True   # bestseller in underrated restaurant = gem
            elif dish_rating is not None and dish_rating >= MIN_DISH_RATING:
                is_hidden_gem = True   # high-rated dish in underrated restaurant

    market_score = round(dish_rating * math.log10(dish_votes + 1), 4) if dish_rating and dish_votes else None

    return {
        "platform":          restaurant["platform"],
        "city":              restaurant.get("city", "dehradun"),
        "area":              restaurant.get("area", ""),
        "restaurant_name":   restaurant["name"],
        "restaurant_rating": rest_rating,
        "dish_name":         dish_name.strip(),
        "dish_price":        price_int,
        "dish_rating":       dish_rating,
        "dish_votes":        dish_votes,
        "is_bestseller":     is_bestseller,
        "is_veg":            is_veg_infer,
        "sentiment_score":   0.0,
        "sentiment_label":   "neutral",
        "gem_score":         _calc_gem_score(dish_rating, dish_votes, 0.0, is_bestseller, rest_rating, price_for_two),
        "is_hidden_gem":     is_hidden_gem,
        "price_segment":     _segment(price_int),
        "market_score":      market_score,
        "scraped_at":        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url":    restaurant.get("url", ""),
    }


def _calc_gem_score(dish_rating, dish_votes, sentiment, is_bestseller,
                    rest_rating=None, price_for_two=None) -> float:
    """
    Revised formula — works even when dish_rating/votes are null.
    
    Signal 1 (40%): Dish quality
      - If dish_rating available: dish_rating/5
      - Else: bestseller=1.0, normal=0.6 (neutral assumption)
    
    Signal 2 (25%): Restaurant underratedness  
      - Lower restaurant rating = higher hidden gem potential
      - (5 - rest_rating) / 5  — so 3.5 rated rest scores higher than 4.5
    
    Signal 3 (25%): Price value
      - Budget dishes in low-rated restaurants = best value
      - Normalized from price_for_two estimate
    
    Signal 4 (10%): NLP sentiment
    """
    # Signal 1: Dish quality
    if dish_rating is not None:
        quality = dish_rating / 5.0
    else:
        quality = 0.80 if is_bestseller else 0.60

    # Signal 2: Restaurant underratedness (inverted rating)
    if rest_rating is not None:
        underrated = max(0.0, (5.0 - rest_rating) / 5.0)
    else:
        underrated = 0.5

    # Signal 3: Price value (lower price_for_two = better value)
    if price_for_two is not None and price_for_two > 0:
        # ₹200 for two = 1.0 (excellent value), ₹3000 = 0.0 (expensive)
        value = max(0.0, min(1.0, 1.0 - (price_for_two - 200) / 2800))
    else:
        value = 0.5

    # Signal 4: NLP sentiment
    s = ((sentiment or 0.0) + 1.0) / 2.0

    # Bestseller multiplier
    bestseller_bonus = 0.10 if is_bestseller else 0.0

    score = (
        quality   * W_RATING   +
        underrated * W_VOTES   +
        value      * W_SENTIMENT +
        s          * bestseller_bonus
    ) * 100

    return round(min(100.0, score), 2)


def _segment(price) -> str:
    if price is None:          return "unknown"
    if price <= PRICE_BUDGET_MAX: return "budget"
    if price <= PRICE_MID_MAX:    return "mid"
    return "luxury"


def _deep_find(data: Any, keys: list) -> list:
    result = []
    def walk(node):
        if isinstance(node, dict):
            for k, v in node.items():
                if k in keys and isinstance(v, list):
                    result.extend([x for x in v if isinstance(x, dict)])
                walk(v)
        elif isinstance(node, list):
            for v in node: walk(v)
    walk(data)
    return result

def _pick(data, keys):
    if not isinstance(data, dict): return None
    for k in keys:
        if k in data and data[k] not in (None, ""): return data[k]
    return None

def _as_float(val):
    try: return float(val)
    except: return None

def _as_int(val):
    try: return int(float(str(val).replace(",", "")))
    except: return None

def _format_price(raw) -> str | None:
    if raw in (None, ""): return None
    if isinstance(raw, (int, float)):
        val = float(raw)
        if val >= 1000: val /= 100
        return f"₹{val:.0f}"
    s = str(raw)
    return s if s.startswith("₹") else f"₹{s}"

def _price_to_int(price_str) -> int | None:
    if not price_str: return None
    m = re.search(r"\d+", str(price_str))
    return int(m.group()) if m else None

def _parse_rating_from_text(text: str):
    """Extract restaurant rating — looks for X.X pattern near 'Ratings' text."""
    if not text:
        return None
    # Pattern: "4.3\n710\nDining Ratings" — rating is above the votes
    lines = text.splitlines()
    for i, line in enumerate(lines):
        line = line.strip()
        if 'rating' in line.lower() and i >= 2:
            # Check 2 lines above for X.X pattern
            for j in range(1, 3):
                candidate = lines[i-j].strip() if i-j >= 0 else ''
                m = re.match(r'^([1-5]\.[0-9])$', candidate)
                if m:
                    return _as_float(m.group(1))
    # Fallback: first X.X in text
    m = re.search(r'\b([1-5]\.[0-9])\b', text)
    return _as_float(m.group(1)) if m else None

def _parse_inline_rating(text: str):
    m = re.search(r"\b([1-5]\.[0-9])\b", text)
    return _as_float(m.group(1)) if m else None

def _parse_votes(text: str):
    m = re.search(r"(\d[\d,]*)\s*(?:votes?|ratings?|reviews?)", text, re.I)
    if m: return _as_int(m.group(1))
    m2 = re.search(r"\((\d+)\)", text)
    return int(m2.group(1)) if m2 else None

def _dedupe(rows: list) -> list:
    seen = set()
    out = []
    for r in rows:
        key = (r["platform"], r["restaurant_name"].lower(), r["dish_name"].lower())
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out
