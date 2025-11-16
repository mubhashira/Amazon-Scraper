import time
import random
import os
from datetime import datetime
import pandas as pd
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# --- CONFIGURATION ---
SEARCH_TERM = "laptop"
BASE_URL = "https://www.amazon.in"
PAGES_TO_SCRAPE = 3


# --- SETUP DRIVER ---
def setup_driver():
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")

    # Strong real-user agent
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/118.0.5993.70 Safari/537.36"
    )

    driver = uc.Chrome(options=options)
    return driver


# --- SAFE TEXT GETTER ---
def safe_text(el):
    return el.get_text(strip=True) if el else None


# --- PARSE AMAZON PRODUCTS ---
def parse_products(html):
    soup = BeautifulSoup(html, "html.parser")

    # Updated selector (2025) — all product cards include data-asin
    results = soup.select("div[data-asin]:not([data-asin=''])")

    products = []

    for item in results:
        title = safe_text(item.select_one("h2 a span"))
        price = safe_text(item.select_one(".a-price .a-offscreen"))
        rating = safe_text(item.select_one("span.a-icon-alt"))
        image_url = item.select_one("img.s-image")
        image_url = image_url["src"] if image_url else None

        # Skip incomplete products
        if not title or not price or not image_url:
            continue

        products.append({
            "Title": title,
            "Price": price,
            "Rating": rating,
            "Image_URL": image_url
        })

    return products


# --- SAVE TO CSV ---
def save_to_csv(data):
    folder = "output"
    os.makedirs(folder, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file_path = f"{folder}/{SEARCH_TERM}_amazon_{timestamp}.csv"

    pd.DataFrame(data).to_csv(file_path, index=False, encoding="utf-8")
    print(f"\n✅ Saved {len(data)} items to: {file_path}\n")


# --- MAIN SCRAPER ---
def main():
    print(f"🔥 Starting Amazon scraper for: {SEARCH_TERM}\n")

    driver = setup_driver()
    all_products = []

    search_url = f"{BASE_URL}/s?k={SEARCH_TERM.replace(' ', '+')}"

    for page in range(1, PAGES_TO_SCRAPE + 1):

        print(f"📄 Scraping page {page}...")
        driver.get(search_url)

        # Wait until Amazon loads products
        try:
            WebDriverWait(driver, 15).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div[data-asin]:not([data-asin=''])"))
            )
        except:
            print("❌ Amazon blocked us or CAPTCHA appeared.")
            print("Manually solve CAPTCHA then press Enter...")
            input()
            continue

        # Parse page
        products = parse_products(driver.page_source)
        print(f"✅ Found {len(products)} products on this page.")

        all_products.extend(products)

        # Find Next button
        soup = BeautifulSoup(driver.page_source, "html.parser")
        next_btn = soup.select_one("a.s-pagination-next")

        if not next_btn or not next_btn.get("href"):
            print("\n🚫 No next page, stopping.")
            break

        search_url = BASE_URL + next_btn["href"]

        # Random human-like delay
        time.sleep(random.uniform(3, 7))

    # Save output
    driver.quit()
    save_to_csv(all_products)

    print("🎉 Scraping complete!")


if __name__ == "__main__":
    main()
