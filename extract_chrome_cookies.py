#!/usr/bin/env python3
"""
extract_chrome_cookies.py
--------------------------
Tumhare actual Chrome browser se Zomato cookies extract karta hai.
Pehle se Zomato mein logged in hona chahiye Chrome mein.

RUN: python extract_chrome_cookies.py
"""

import json
import os
import sys
import sqlite3
import shutil
import tempfile

def find_chrome_cookie_db():
    """Chrome cookie database location dhundho."""
    possible_paths = [
        # Windows
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cookies"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Network\Cookies"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Profile 1\Cookies"),
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Profile 1\Network\Cookies"),
        # Mac
        os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Cookies"),
        # Linux
        os.path.expanduser("~/.config/google-chrome/Default/Cookies"),
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return path
    return None


def extract_zomato_cookies(cookie_db_path: str) -> list:
    """
    Chrome ke SQLite cookie DB se Zomato cookies nikalo.
    Chrome cookies encrypted hoti hain Windows pe — 
    isliye hum playwright format mein basic cookies save karenge.
    """
    # Chrome DB ko temp location pe copy karo (lock avoid karne ke liye)
    tmp = tempfile.mktemp(suffix=".db")
    shutil.copy2(cookie_db_path, tmp)

    cookies = []
    try:
        conn = sqlite3.connect(tmp)
        cursor = conn.cursor()

        # Zomato domain ki cookies fetch karo
        cursor.execute("""
            SELECT name, host_key, path, expires_utc, is_secure, 
                   is_httponly, samesite, encrypted_value
            FROM cookies
            WHERE host_key LIKE '%zomato.com%'
        """)

        rows = cursor.fetchall()
        conn.close()

        print(f"\n  Found {len(rows)} Zomato cookies in Chrome")

        for row in rows:
            name, host, path, expires, secure, httponly, samesite, enc_val = row

            # Samesite mapping
            samesite_map = {0: "None", 1: "Lax", 2: "Strict"}
            samesite_str = samesite_map.get(samesite, "Lax")

            # Expires: Chrome stores microseconds since 1601-01-01
            # Convert to Unix timestamp
            if expires > 0:
                expires_unix = (expires / 1000000) - 11644473600
            else:
                expires_unix = -1

            cookie = {
                "name":     name,
                "value":    "",          # Encrypted value — we'll use a different method
                "domain":   host,
                "path":     path,
                "expires":  expires_unix,
                "httpOnly": bool(httponly),
                "secure":   bool(secure),
                "sameSite": samesite_str,
            }
            cookies.append(cookie)

    except Exception as e:
        print(f"  [ERROR] Could not read cookies: {e}")
    finally:
        os.unlink(tmp)

    return cookies


def try_browser_cookie3():
    """
    browser-cookie3 library se cookies extract karo.
    Yeh automatically decryption handle karta hai.
    """
    try:
        import browser_cookie3
        print("  [METHOD] Using browser_cookie3 library...")

        # Chrome se Zomato cookies
        cj = browser_cookie3.chrome(domain_name=".zomato.com")
        cookies = []
        for c in cj:
            cookies.append({
                "name":     c.name,
                "value":    c.value,
                "domain":   c.domain,
                "path":     c.path,
                "expires":  c.expires if c.expires else -1,
                "httpOnly": False,
                "secure":   bool(c.secure),
                "sameSite": "Lax",
            })
        return cookies
    except ImportError:
        return None
    except Exception as e:
        print(f"  [browser_cookie3 error] {e}")
        return None


def create_manual_cookie_guide():
    """Browser se manually cookies copy karne ka guide."""
    guide = """
╔══════════════════════════════════════════════════════════╗
║          MANUAL COOKIE EXTRACTION GUIDE                  ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  Automatic extraction failed. Manual steps:             ║
║                                                          ║
║  1. Chrome mein Zomato.com kholo (already logged in ho) ║
║                                                          ║
║  2. F12 dabaao (DevTools khulega)                       ║
║                                                          ║
║  3. "Application" tab click karo                        ║
║                                                          ║
║  4. Left sidebar mein:                                   ║
║     Storage → Cookies → https://www.zomato.com          ║
║                                                          ║
║  5. Yeh values copy karo (important ones):               ║
║     - PHPSESSID                                          ║
║     - csrf                                               ║
║     - fbcity                                             ║
║     - locus                                              ║
║     - session_id                                         ║
║                                                          ║
║  6. cookies_manual.json file mein paste karo             ║
║     (format neeche diya hai)                             ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
"""
    print(guide)

    template = [
        {
            "name": "PHPSESSID",
            "value": "PASTE_VALUE_HERE",
            "domain": ".zomato.com",
            "path": "/",
            "expires": -1,
            "httpOnly": True,
            "secure": True,
            "sameSite": "Lax"
        },
        {
            "name": "csrf",
            "value": "PASTE_VALUE_HERE",
            "domain": ".zomato.com",
            "path": "/",
            "expires": -1,
            "httpOnly": False,
            "secure": True,
            "sameSite": "Lax"
        },
        {
            "name": "fbcity",
            "value": "35",
            "domain": ".zomato.com",
            "path": "/",
            "expires": -1,
            "httpOnly": False,
            "secure": True,
            "sameSite": "Lax"
        },
        {
            "name": "locus",
            "value": "PASTE_VALUE_HERE",
            "domain": "www.zomato.com",
            "path": "/",
            "expires": -1,
            "httpOnly": False,
            "secure": True,
            "sameSite": "Lax"
        },
    ]

    template_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies_template.json")
    with open(template_path, "w", encoding="utf-8") as f:
        json.dump(template, f, indent=2, ensure_ascii=False)
    print(f"  Template saved: {template_path}")
    print("  Isme apni values paste karo aur file ka naam cookies.json karo\n")


def main():
    print("\n" + "="*55)
    print("  CHROME COOKIE EXTRACTOR — Zomato")
    print("="*55)

    # Check karo Chrome mein Zomato pe login hai
    print("\n  Kya aap Chrome mein Zomato pe logged in hain? (y/n): ", end="")
    ans = input().strip().lower()
    if ans != 'y':
        print("\n  Pehle Chrome mein Zomato.com pe login karo, phir run karo.")
        return

    cookie_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookies.json")

    # Method 1: browser_cookie3 (best - handles decryption)
    print("\n  [STEP 1] Trying browser_cookie3 library...")
    cookies = try_browser_cookie3()

    if cookies:
        print(f"  [SUCCESS] {len(cookies)} cookies extracted!")
        with open(cookie_path, "w", encoding="utf-8") as f:
            json.dump(cookies, f, indent=2, ensure_ascii=False)
        print(f"  Saved to: {cookie_path}")
        print("\n  Ab python main.py run karo!\n")
        return

    # Method 2: Install browser_cookie3 and retry
    print("  browser_cookie3 not installed. Installing...")
    import subprocess
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "browser-cookie3", "-q"],
        capture_output=True, text=True
    )
    if result.returncode == 0:
        print("  Installed! Retrying...")
        cookies = try_browser_cookie3()
        if cookies:
            print(f"  [SUCCESS] {len(cookies)} cookies extracted!")
            with open(cookie_path, "w", encoding="utf-8") as f:
                json.dump(cookies, f, indent=2, ensure_ascii=False)
            print(f"  Saved to: {cookie_path}")
            print("\n  Ab python main.py run karo!\n")
            return

    # Method 3: Manual guide
    print("  Auto extraction failed. Manual method batata hoon...\n")
    create_manual_cookie_guide()


if __name__ == "__main__":
    main()
