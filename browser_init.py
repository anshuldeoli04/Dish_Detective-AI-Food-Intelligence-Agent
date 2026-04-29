import asyncio
import json
import os
import random

from playwright.async_api import async_playwright, BrowserContext, Page
from playwright_stealth import stealth_async
from fake_useragent import UserAgent

from config import HEADLESS, TIMEOUT, COOKIE_PATH

FALLBACK_UAS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_4_1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
]

def get_ua() -> str:
    return random.choice(FALLBACK_UAS)

def browser_headers(referer: str) -> dict:
    return {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9,hi;q=0.8",
        "Cache-Control": "max-age=0",
        "Referer": referer,
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Upgrade-Insecure-Requests": "1",
    }

async def create_context(playwright, referer: str = "https://www.zomato.com"):
    browser = await playwright.chromium.launch(
        headless=HEADLESS,
        channel="chrome",        # ← real Chrome fingerprint
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ],
    )
    context = await browser.new_context(
        user_agent=get_ua(),
        viewport={"width": 1512, "height": 982},
        locale="en-IN",
        timezone_id="Asia/Kolkata",
        geolocation={"latitude": 30.3165, "longitude": 78.0322},  # Dehradun
        permissions=["geolocation"],
        color_scheme="light",
        java_script_enabled=True,
        extra_http_headers=browser_headers(referer),
    )
    context.set_default_timeout(TIMEOUT)

    # Load saved cookies
    if os.path.exists(COOKIE_PATH):
        try:
            with open(COOKIE_PATH) as f:
                await context.add_cookies(json.load(f))
            print("  [BROWSER] Cookies loaded")
        except Exception:
            pass

    return browser, context

async def new_stealth_page(context: BrowserContext) -> Page:
    page = await context.new_page()
    await stealth_async(page)
    return page

async def save_cookies(context: BrowserContext):
    try:
        cookies = await context.cookies()
        with open(COOKIE_PATH, "w") as f:
            json.dump(cookies, f)
    except Exception:
        pass

async def jitter(lo=1.5, hi=4.0):
    await asyncio.sleep(random.uniform(lo, hi))

async def human_scroll(page: Page, cycles: int = 10):
    for _ in range(cycles):
        await page.mouse.wheel(0, random.randint(300, 900))
        await jitter(0.4, 1.2)
