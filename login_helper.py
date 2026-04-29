#!/usr/bin/env python3
"""
login_helper.py — Zomato mein ek baar manually login karo
Cookies automatically save ho jaayengi
Phir main.py run karo — logged-in session reuse hogi

RUN: python login_helper.py
"""
import asyncio
import json
import sys
import io

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from config import COOKIE_PATH, TIMEOUT


async def manual_login():
    print("\n" + "="*55)
    print("  ZOMATO LOGIN HELPER")
    print("="*55)
    print("""
  Yeh script ek browser window kholegi.
  
  STEPS:
  1. Browser window mein Zomato pe login karo
     (Phone number ya Google se)
  2. Login complete hone ke baad yahan Enter dabaao
  3. Cookies automatically save ho jaayengi
  4. Phir main.py normal run karo
  
  NOTE: HEADLESS = False automatically set hai
""")
    input("  Ready? Press Enter to open browser...")

    async with async_playwright() as pw:
        browser = await pw.chromium.launch(
            headless=False,        # MUST be visible for manual login
            channel="chrome",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-first-run",
                "--no-default-browser-check",
                "--no-sandbox",
            ],
        )

        context = await browser.new_context(
            viewport={"width": 1366, "height": 768},
            locale="en-IN",
            timezone_id="Asia/Kolkata",
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        )
        context.set_default_timeout(TIMEOUT)

        page = await context.new_page()
        await stealth_async(page)

        print("\n  [BROWSER] Opening Zomato...")
        await page.goto("https://www.zomato.com/dehradun", wait_until="domcontentloaded")

        print("\n  [BROWSER] Browser khul gaya!")
        print("  Browser mein login karo aur phir yahan Enter dabaao...")
        input("\n  Login complete ho gaya? Enter dabaao: ")

        # Save cookies
        cookies = await context.cookies()
        with open(COOKIE_PATH, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2)

        print(f"\n  [SUCCESS] {len(cookies)} cookies saved to {COOKIE_PATH}")
        print("\n  Ab main.py run karo — logged-in session use hogi!")
        print("="*55 + "\n")

        await browser.close()


if __name__ == "__main__":
    asyncio.run(manual_login())
