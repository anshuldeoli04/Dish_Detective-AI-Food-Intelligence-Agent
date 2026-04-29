#!/usr/bin/env python3
"""
The-OG-Food Data Agent v2
Run: python main.py
"""
import asyncio
import sys
import io
import traceback
from datetime import datetime

# Fix encoding for emoji support on Windows
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

from playwright.async_api import async_playwright

from config import DEHRADUN_AREAS, PLATFORM, MAX_RESTAURANTS_PER_AREA
from browser_init import create_context, save_cookies, jitter
from scraper import discover_restaurants, extract_dishes
from storage import save, show_top_gems


async def run(
    areas:    list[str] = None,
    platform: str       = None,
    max_r:    int       = None,
):
    areas    = areas    or DEHRADUN_AREAS
    platform = platform or PLATFORM
    limit    = max_r    or MAX_RESTAURANTS_PER_AREA

    start = datetime.now()
    print("\n" + "🍽  " * 20)
    print("  THE-OG-FOOD AGENT v2 — STARTING")
    print(f"  Platform : {platform.upper()}")
    print(f"  Areas    : {areas}")
    print(f"  Max rest : {limit}")
    print("🍽  " * 20 + "\n")

    stats = {"restaurants": 0, "dishes": 0, "gems": 0, "errors": 0}
    all_dishes = []

    async with async_playwright() as pw:
        for area in areas:
            referer = f"https://www.zomato.com/dehradun/{area}-restaurants"
            browser, context = await create_context(pw, referer=referer)

            area_dishes = 0
            try:
                # Step 1: Find restaurants
                restaurants = await discover_restaurants(context, area, platform)
                restaurants = restaurants[:limit]
                stats["restaurants"] += len(restaurants)

                # Step 2: For each restaurant get dishes
                for i, rest in enumerate(restaurants, 1):
                    print(f"\n  [{i}/{len(restaurants)}] {rest['name']}")
                    try:
                        dishes = await asyncio.wait_for(extract_dishes(context, rest), timeout=75)
                        gems   = [d for d in dishes if d.get("is_hidden_gem")]
                        if gems:
                            print(f"    ✨ {len(gems)} Hidden Gem(s)!")
                            for g in gems[:2]:
                                print(f"       → {g['dish_name']} "
                                      f"dish:{g['dish_rating']} "
                                      f"rest:{g['restaurant_rating']} "
                                      f"score:{g['gem_score']}")
                        stats["dishes"] += len(dishes)
                        stats["gems"]   += len(gems)
                        area_dishes += len(dishes)
                        all_dishes.extend(dishes)
                    except asyncio.TimeoutError:
                        print("    [TIMEOUT] Menu extraction took too long; skipped.")
                        stats["errors"] += 1
                    except Exception as e:
                        print(f"    [ERROR] {e}")
                        stats["errors"] += 1
                    await jitter()

                if platform == "zomato" and area_dishes == 0:
                    print(f"\n  [FALLBACK] No dishes in {area} on Zomato, trying Swiggy...")
                    sw_restaurants = await discover_restaurants(context, area, "swiggy")
                    sw_restaurants = sw_restaurants[:min(limit, 10)]
                    stats["restaurants"] += len(sw_restaurants)
                    for i, rest in enumerate(sw_restaurants, 1):
                        print(f"\n  [SWIGGY {i}/{len(sw_restaurants)}] {rest['name']}")
                        try:
                            dishes = await asyncio.wait_for(extract_dishes(context, rest), timeout=75)
                            gems = [d for d in dishes if d.get("is_hidden_gem")]
                            stats["dishes"] += len(dishes)
                            stats["gems"] += len(gems)
                            all_dishes.extend(dishes)
                        except asyncio.TimeoutError:
                            print("    [TIMEOUT] Menu extraction took too long; skipped.")
                            stats["errors"] += 1
                        except Exception as e:
                            print(f"    [ERROR] {e}")
                            stats["errors"] += 1
                        await jitter()

            except Exception as e:
                print(f"  [AREA ERROR] {area}: {e}")
                traceback.print_exc()
            finally:
                await save_cookies(context)
                await context.close()
                await browser.close()

    # Step 3: Save
    if all_dishes:
        save(all_dishes)

    # Summary
    dur = (datetime.now() - start).seconds
    print(f"\n{'='*55}")
    print(f"  DONE in {dur}s")
    print(f"  Restaurants : {stats['restaurants']}")
    print(f"  Dishes      : {stats['dishes']}")
    print(f"  Hidden Gems : {stats['gems']}")
    print(f"  Errors      : {stats['errors']}")
    print(f"{'='*55}")
    show_top_gems()
    return stats


# ── ENTRY POINTS ────────────────────────────────────────────

async def test_run():
    """Quick test — all configured areas, higher restaurant limit."""
    return await run(areas=DEHRADUN_AREAS, max_r=15)


if __name__ == "__main__":
    asyncio.run(run())
