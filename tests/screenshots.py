"""Capture full-page screenshots of the deployed site.

Usage:  python tests/screenshots.py [base_url]
Output: docs/screenshots/<page>-<lang>-<width>.jpg  (6 pages x kk/ru/en x 1440/375)

Uses Playwright (pip install playwright && python -m playwright install chromium).
Real Chromium is required: InfinityFree serves a JavaScript bot check (?i=1)
that curl cannot pass.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else "https://sanzhar-saparkhan.infinityfree.io").rstrip("/")
OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "screenshots"
PAGES = {
    "index": "/index.html",
    "education": "/education.html",
    "projects": "/projects.html",
    "about": "/about.html",
    "contact": "/contact.html",
    "404": "/this-page-does-not-exist",   # real ErrorDocument 404, not /404.html
}
LANGS = ["kk", "ru", "en"]
WIDTHS = {1440: 900, 375: 812}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in WIDTHS.items():
            # reduced motion: scroll-reveal blocks are visible at once in full-page shots
            ctx = browser.new_context(viewport={"width": width, "height": height},
                                      reduced_motion="reduce", color_scheme="light")
            page = ctx.new_page()
            page.goto(BASE + "/", wait_until="networkidle")   # pass the bot check once
            for name, path in PAGES.items():
                for lang in LANGS:
                    page.goto(f"{BASE}{path}?lang={lang}", wait_until="networkidle")
                    page.wait_for_function("document.documentElement.lang === '%s'" % lang)
                    target = OUT / f"{name}-{lang}-{width}.jpg"
                    page.screenshot(path=str(target), full_page=True, type="jpeg", quality=80)
                    print("saved", target.name)
            ctx.close()
        browser.close()


if __name__ == "__main__":
    main()
