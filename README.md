# 🍽️ Dish Detective Agent

> **Zero-cost AI automation agent** that scrapes dish-level intelligence from Zomato & Swiggy — surfacing "Hidden Gems" that no one else is talking about.

---

## 💡 What is a Hidden Gem?

A **Hidden Gem** is a dish rated **4.5+** inside a restaurant rated **below 4.0** overall.

These dishes are buried by their restaurant's low aggregate rating — but the food itself is exceptional. Our agent finds them automatically, at scale, across every area of a city.

```
Restaurant Rating: 3.6  ← low overall
Dish: Butter Chicken
Dish Rating: 4.8 ⭐       ← Hidden Gem 💎
Dish Votes: 340          ← 340 people agree
```

---

## 🚀 Quick Start

### Option 1: Run Full Scraper
```bash
python main.py
```
Scrapes live data from Zomato & Swiggy for all configured areas.

### Option 2: Run Demo Mode (Recommended for Testing)
```bash
python demo.py
```
Generates realistic sample data to test the complete pipeline and file generation.

---

## 💡 What is a Hidden Gem?

A **Hidden Gem** is a dish rated **4.5+** inside a restaurant rated **below 4.0** overall.
- **Area-wise scanning** — Jakhan, Rajpur Road, Race Course (Dehradun)
- **API Interception** — captures internal JSON for clean structured data
- **DOM Fallback** — if API gives nothing, parses rendered HTML
- **Stealth Browser** — `playwright-stealth` + `channel="chrome"` + human-like scrolling
- **Retry Logic** — handles `ERR_HTTP2_PROTOCOL_ERROR` with exponential backoff
- **4-Factor Gem Scoring** — dish rating × votes × NLP sentiment × bestseller tag
- **Price Segmentation** — Budget (₹0–200) / Mid (₹200–600) / Luxury (₹600+)
- **Auto Deduplication** — safe to run multiple times, no duplicate rows
- **CSV + JSON output** — ready for Excel, Pandas, or any BI tool

---

## 📊 Output Schema

| Field | Type | Description |
|---|---|---|
| `platform` | string | zomato / swiggy |
| `restaurant_name` | string | Restaurant name |
| `restaurant_rating` | float | Overall restaurant rating |
| `dish_name` | string | Dish name |
| `dish_price` | int | Price in ₹ |
| `dish_rating` | float | Dish-level rating |
| `dish_votes` | int | Number of dish ratings |
| `is_bestseller` | bool | Bestseller tag present |
| `gem_score` | float | 0–100 composite score |
| `is_hidden_gem` | bool | True if dish≥4.5 & rest<4.0 |
| `price_segment` | string | budget / mid / luxury |
| `market_score` | float | dish_rating × log10(votes+1) |
| `area` | string | Jakhan, Rajpur Road, etc. |
| `scraped_at` | datetime | Timestamp |

---

## 🧠 Gem Scoring Formula

```
gem_score = (
    (dish_rating / 5.0)          × 0.40   ← quality
  + log(votes+1) / log(1000)     × 0.25   ← popularity
  + (sentiment + 1) / 2          × 0.25   ← NLP signal
  + (1 if bestseller else 0)     × 0.10   ← platform badge
) × 100
```

---

## ⚙️ Setup

```bash
# 1. Clone
git clone https://github.com/yourusername/og-food-agent.git
cd og-food-agent

# 2. Virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt
playwright install chromium

# 4. Optional: Proxy for cloud environments
# Create .env:
# PROXY_URL=http://user:pass@host:port
```

---


---

## 🔐 Login Mode (Recommended for Best Results)

Zomato logged-in session mein zyada data milta hai. Ek baar manually login karo:

```bash
# Step 1: Login helper chalao
python login_helper.py

# Browser khulegaa → Zomato pe manually login karo
# Enter dabaao → cookies save ho jaayengi

# Step 2: Ab normal run karo (logged-in session use hogi)
python main.py
```

> Cookies `cookies.json` mein save hoti hain — baar baar login ki zaroorat nahi.

## ▶️ Usage

```bash
# Quick test — 3 restaurants, Jakhan only
python -c "import asyncio; from main import test_run; asyncio.run(test_run())"

# Full run
python main.py

# Headed mode (browser visible — for debugging)
# Set HEADLESS = False in config.py, then run python main.py
```

---

## 📁 Project Structure

```
og-food-agent/
├── main.py          ← Orchestrator — run this
├── config.py        ← All settings (cities, thresholds, weights)
├── browser_init.py  ← Stealth Playwright browser launcher
├── scraper.py       ← Restaurant discovery + dish extraction
├── storage.py       ← CSV save with deduplication
├── requirements.txt
└── output/
    └── hidden_gems.csv
```

---

## 🛡️ Anti-Bot Strategy

| Detection Vector | Mitigation |
|---|---|
| `navigator.webdriver` | `playwright-stealth` patches to `undefined` |
| Headless fingerprint | `channel="chrome"` real Chrome binary |
| User-Agent | `fake_useragent` rotating real Chrome UAs |
| Scroll behavior | Human-like random mouse wheel |
| Request timing | Random 1.5–4.0s delays |
| HTTP2 blocking | Exponential backoff retry |
| Session | Cookie persistence across runs |

---

## 🗺️ Roadmap

- [x] Zomato scraper — area-based restaurant discovery
- [x] Dish-level extraction (API interception + DOM fallback)
- [x] Hidden Gem classification
- [x] 4-factor gem scoring
- [x] CSV output with deduplication
- [ ] Swiggy scraper (Phase 2)
- [ ] Review-level NLP sentiment (Phase 2)
- [ ] Multi-city support — Mumbai, Delhi, Bangalore
- [ ] Streamlit dashboard
- [ ] Scheduled runs via GitHub Actions

---

## ⚠️ Disclaimer

Personal and research use only. Comply with Zomato/Swiggy Terms of Service. Do not resell scraped data.

---
