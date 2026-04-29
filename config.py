import os

# ── TARGETS ─────────────────────────────────────────────────
DEHRADUN_AREAS = ["jakhan", "race-course", "rajpur-road"]

CITIES   = ["dehradun"]
PLATFORM = "zomato"   # "zomato" or "swiggy"

# ── LIMITS ──────────────────────────────────────────────────
MAX_RESTAURANTS_PER_AREA = 5
MAX_DISHES_PER_RESTAURANT = 60

# ── DELAYS (seconds) ────────────────────────────────────────
MIN_DELAY = 1.5
MAX_DELAY = 4.0

# ── BROWSER ─────────────────────────────────────────────────
HEADLESS = False    # False = better data access, fewer blocks
RETRIES  = 3
TIMEOUT  = 90_000   # ms

# ── HIDDEN GEM THRESHOLDS ───────────────────────────────────
MIN_DISH_RATING = 4.0   # 4.5 se 4.0 kiya — zyada gems milenge
MAX_REST_RATING = 4.0
MIN_DISH_VOTES  = 5     # 10 se 5 kiya — chhote restaurants ke liye

# ── PRICE SEGMENTS (INR) ────────────────────────────────────
PRICE_BUDGET_MAX = 200
PRICE_MID_MAX    = 600

# ── SCORING WEIGHTS ─────────────────────────────────────────
W_RATING     = 0.40
W_VOTES      = 0.25
W_SENTIMENT  = 0.25
W_BESTSELLER = 0.10

# ── PATHS ───────────────────────────────────────────────────
BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR  = os.path.join(BASE_DIR, "output")
CSV_PATH    = os.path.join(OUTPUT_DIR, "hidden_gems.csv")
COOKIE_PATH = os.path.join(BASE_DIR, "cookies.json")

# ── URL BUILDERS ────────────────────────────────────────────
def zomato_area_url(area: str) -> str:
    return "https://www.zomato.com/dehradun"

def swiggy_area_url(area: str) -> str:
    return f"https://www.swiggy.com/city/dehradun?search={area.replace('-', '%20')}"

# ── CSV COLUMNS ─────────────────────────────────────────────
CSV_COLUMNS = [
    "platform", "city", "area", "restaurant_name", "restaurant_rating",
    "dish_name", "dish_price", "dish_rating", "dish_votes",
    "is_bestseller", "is_veg", "sentiment_score", "sentiment_label",
    "gem_score", "is_hidden_gem", "price_segment",
    "market_score", "scraped_at", "restaurant_url",
]
