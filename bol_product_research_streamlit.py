import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import time, random

# ---------- Config ----------
BASE_SEARCH_URL = "https://www.bol.com/nl/nl/s/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7",
}
REQUEST_TIMEOUT = 15
MIN_SLEEP = 1.0
MAX_SLEEP = 2.5

# ---------- Helpers ----------
def safe_get(url, params=None):
    try:
        resp = requests.get(url, headers=HEADERS, params=params, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            return resp
    except Exception as e:
        st.warning(f"Fout bij ophalen: {e}")
    return None

def _sleep():
    time.sleep(random.uniform(MIN_SLEEP, MAX_SLEEP))

def parse_search_results(html):
    soup = BeautifulSoup(html, "lxml")
    products = []
    cards = soup.select("li[data-test='product-item'], .product-item--row, .product-item")

    for card in cards:
        a = card.select_one('a[href*="/p/"]')
        if not a:
            continue
        url = a["href"]
        if not url.startswith("http"):
            url = "https://www.bol.com" + url
        title = (a.get("title") or a.get_text(strip=True) or "")[:400]
        price = None
        price_node = card.select_one(".promo-price, .product-price, .price")
        if price_node:
            price = price_node.get_text(strip=True)
        rating = None
        reviews = None
        rating_node = card.select_one('[data-test="rating-stars"], .product-rating__score')
        if rating_node:
            rating = rating_node.get_text(strip=True)
        reviews_node = card.select_one(".product-rating__count")
        if reviews_node:
            reviews = reviews_node.get_text(strip=True)
        image = None
        img_node = card.select_one("img")
        if img_node and img_node.get("src"):
            image = img_node["src"]

        products.append(
            {"title": title, "url": url, "price": price, "rating": rating, "reviews": reviews, "image": image}
        )
    return products

# ---------- Streamlit App ----------
st.set_page_config(page_title="Sellutions – Bol.com Product Research", page_icon="🔎", layout="wide")

st.title("Sellutions – Bol.com Product Research")
st.write("Voer zoekwoorden in en bekijk producten van bol.com (experimentele scraper).")

keywords_input = st.text_area("Zoekwoorden (één per regel)", "draadloze oortjes\nsmartwatch")
pages = st.number_input("Aantal pagina's per zoekwoord", 1, 5, 1)
run_button = st.button("Start zoekopdracht")

if run_button:
    keywords = [kw.strip() for kw in keywords_input.split("\n") if kw.strip()]
    all_results = []
    progress = st.progress(0)
    total = len(keywords) * pages
    step = 0

    for kw in keywords:
        st.write(f"🔎 Zoeken naar: **{kw}**")
        for page in range(1, pages + 1):
            params = {"searchtext": kw, "page": page}
            resp = safe_get(BASE_SEARCH_URL, params=params)
            if not resp:
                continue
            products = parse_search_results(resp.text)
            for p in products:
                p["search_keyword"] = kw
            all_results.extend(products)
            step += 1
            progress.progress(step / total)
            _sleep()

    if all_results:
        df = pd.DataFrame(all_results)
        st.success(f"Gevonden {len(df)} producten.")
        st.dataframe(df)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button("Download CSV", csv, "results.csv", "text/csv")

        excel = df.to_excel("results.xlsx", index=False)
        with open("results.xlsx", "rb") as f:
            st.download_button("Download Excel", f, "results.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.caption("Tip: voor grootschalige of commerciële toepassingen, overweeg bol.com's partner-API of overleg met bol.com.  •  Made with ❤️ by Sellutions")
