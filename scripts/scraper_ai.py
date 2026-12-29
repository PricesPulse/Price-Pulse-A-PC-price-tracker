import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus
import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types

DATA_PATH = Path("data/deals.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}

TOP_PER_CATEGORY = 20

HARAVAN_FEEDS = [
    # GearVN
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "man-hinh", "cat": "monitor", "pages": 4},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "ram-pc", "cat": "memory", "pages": 2},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "all", "cat": "auto", "pages": 4},
    # Tin Học Ngôi Sao
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "man-hinh-may-tinh", "cat": "monitor", "pages": 4},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "all", "cat": "auto", "pages": 5},
    # Xgear
    {"store": "Xgear", "base": "https://xgear.net", "slug": "all", "cat": "auto", "pages": 4},
]

XGEAR_HTML_PAGES = [
    {"url": "https://xgear.net/man-hinh", "cat": "monitor"},
    {"url": "https://xgear.net/card-man-hinh", "cat": "gpu"},
    {"url": "https://xgear.net/vga", "cat": "gpu"},
    {"url": "https://xgear.net/cpu", "cat": "cpu"},
]


def to_float(val):
    try:
        return float(val) if val not in (None, "", "null") else 0.0
    except (ValueError, TypeError):
        return 0.0


def parse_vnd_price(text):
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else 0


def detect_category(title, default_cat="auto"):
    t = title.lower().strip()

    # Exclude full prebuilt PCs, laptops, cables, monitor arms, peripherals
    if re.search(r"^(pc |bộ pc|bộ máy|máy bộ|combo |laptop)", t):
        return None
    bad_words = [
        "laptop", "máy tính xách tay", "arm ", "giá treo", "tay đỡ",
        "cáp ", "dây ", "cable", "tản nhiệt", "keo tản", "vệ sinh",
        "giá đỡ", "riser", "vỏ máy", "chuột ", "bàn phím", "tai nghe",
        "ghế ", "balo", "túi ", "lót chuột"
    ]
    if any(b in t for b in bad_words):
        return None

    if default_cat in ("gpu", "monitor", "cpu", "memory"):
        return default_cat

    if any(k in t for k in ["card màn hình", "card man hinh", "card đồ họa", "vga", "rtx", "gtx", "radeon", "rx 6", "rx 7", "rx 9"]):
        return "gpu"
    if any(k in t for k in ["màn hình", "man hinh", "monitor"]):
        return "monitor"
    if any(k in t for k in ["cpu ", "vi xử lý", "ryzen ", "core i3", "core i5", "core i7", "core i9", "core ultra"]):
        return "cpu"
    if any(k in t for k in ["ddr4", "ddr5", "ssd ", "nvme", "ổ cứng"]):
        return "memory"
    return None


def base_score(price, compare):
    discount_pct = round((1 - (price / compare)) * 100) if compare > price > 0 else 0
    return discount_pct, round(min(9.2, 6.2 + (discount_pct * 0.12)), 1)


def build_product_url(base, p, title):
    handle = (p.get("handle") or "").strip()
    raw_url = (p.get("url") or "").strip()
    if raw_url.startswith("http"):
        return raw_url
    if raw_url.startswith("/"):
        return f"{base}{raw_url}"
    if handle:
        return f"{base}/products/{handle}"
    return f"{base}/search?q={quote_plus(title)}"


def fix_img_url(img_url):
    if not img_url:
        return ""
    if img_url.startswith("//"):
        return "https:" + img_url
    if img_url.startswith("http://"):
        return "https://" + img_url[len("http://"):]
    return img_url


def fetch_haravan():
    items = []
    seen_titles = set()

    for src in HARAVAN_FEEDS:
        for page in range(1, src["pages"] + 1):
            url = f"{src['base']}/collections/{src['slug']}/products.json?limit=50&page={page}"
            try:
                resp = requests.get(url, headers=HEADERS, timeout=15)
                if resp.status_code != 200 or "application/json" not in resp.headers.get("Content-Type", ""):
                    break
                products = resp.json().get("products", [])
                if not products:
                    break

                for p in products:
                    title = (p.get("title") or "").strip()
                    cat = detect_category(title, src["cat"])
                    if not cat:
                        continue

                    variants = p.get("variants") or []
                    if not variants:
                        continue
                    v = variants[0]
                    if v.get("available") is False:
                        continue

                    price = to_float(v.get("price"))
                    compare = to_float(v.get("compare_at_price"))
                    if price < 300_000:
                        continue

                    key = (src["store"], title.lower())
                    if key in seen_titles:
                        continue
                    seen_titles.add(key)

                    discount_pct, score = base_score(price, compare)
                    images = p.get("images") or []
                    img_url = fix_img_url(images[0].get("src", "") if images else "")
                    product_url = build_product_url(src["base"], p, title)

                    items.append({
                        "id": f"{src['store'].lower()}-{cat}-{p.get('id')}",
                        "region": "VN",
                        "store": src["store"],
                        "category": cat,
                        "title": title,
                        "price": int(price),
                        "original_price": int(compare) if compare > price else 0,
                        "discount_pct": discount_pct,
                        "specs": [],
                        "value_score": score,
                        "ai_verdict": (
                            f"{discount_pct}% off at {src['store']}."
                            if discount_pct > 0 else f"Listed at {src['store']}."
                        ),
                        "image": img_url,
                        "url": product_url,
                    })
            except Exception as e:
                print(f"Haravan error {url}: {e}")
                break

    return items


def fetch_xgear_html(seen_titles):
    items = []
    for src in XGEAR_HTML_PAGES:
        try:
            resp = requests.get(src["url"], headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                continue
            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select("li.product-item, div.product-item-info, div.product-loop")

            for idx, card in enumerate(cards):
                title_el = card.select_one("a.product-item-link, h3 a, .product-name a")
                if not title_el:
                    continue
                title = title_el.get_text(strip=True)
                cat = detect_category(title, src["cat"])
                if not cat:
                    continue

                price_el = card.select_one(".special-price .price, .price-final_price .price, .proloop-price--highlight, .price")
                old_el = card.select_one(".old-price .price, .proloop-price--compare, del")
                price = parse_vnd_price(price_el.get_text() if price_el else "")
                compare = parse_vnd_price(old_el.get_text() if old_el else "")
                if price < 300_000:
                    continue

                key = ("Xgear", title.lower())
                if key in seen_titles:
                    continue
                seen_titles.add(key)

                img_el = card.select_one("img")
                img_url = fix_img_url((img_el.get("data-src") or img_el.get("src") or "") if img_el else "")

                href = (title_el.get("href") or "").strip()
                if href.startswith("/"):
                    href = "https://xgear.net" + href
                elif not href.startswith("http"):
                    href = f"https://xgear.net/catalogsearch/result/?q={quote_plus(title)}"

                discount_pct, score = base_score(price, compare)
                items.append({
                    "id": f"xgear-{cat}-{idx}-{abs(hash(title)) % 100000}",
                    "region": "VN",
                    "store": "Xgear",
                    "category": cat,
                    "title": title,
                    "price": price,
                    "original_price": compare if compare > price else 0,
                    "discount_pct": discount_pct,
                    "specs": [],
                    "value_score": score,
                    "ai_verdict": (
                        f"{discount_pct}% off at Xgear."
                        if discount_pct > 0 else "Listed at Xgear."
                    ),
                    "image": img_url,
                    "url": href,
                })
        except Exception as e:
            print(f"Xgear HTML error {src['url']}: {e}")
    return items


def rate_category_with_gemini(client, category, cat_items):
    if not cat_items:
        return []

    candidates = sorted(
        cat_items,
        key=lambda x: (x["discount_pct"], x["value_score"]),
        reverse=True,
    )[:45]

    payload = [
        {
            "id": d["id"],
            "store": d["store"],
            "title": d["title"],
            "price_vnd": d["price"],
            "original_price_vnd": d["original_price"],
            "discount_pct": d["discount_pct"],
        }
        for d in candidates
    ]

    prompt = (
        f"You are a PC hardware expert evaluating ALL {category.upper()} listings in Vietnam.\n"
        "Compare their specs vs. price in VND and discount percentage.\n"
        "Return a JSON array for EVERY item below with keys:\n"
        "- id (string, exact match)\n"
        "- specs (array of up to 4 short spec tags, e.g. ['27\" IPS', '180Hz', '2K', '1ms'] or ['16GB GDDR7', 'RTX 5060 Ti', 'DLSS 4'])\n"
        "- value_score (number 1.0 to 10.0, judging real value-for-money in Vietnam right now; reserve 9.0+ for true standout deals)\n"
        "- ai_verdict (1 short English sentence explaining the value)\n\n"
        f"Items:\n{json.dumps(payload, ensure_ascii=False)}"
    )

    try:
        resp = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        raw = re.sub(r"^```json|```$", "", resp.text.strip(), flags=re.MULTILINE).strip()
        rated_map = {item["id"]: item for item in json.loads(raw)}

        for d in candidates:
            if d["id"] in rated_map:
                ai = rated_map[d["id"]]
                d["specs"] = ai.get("specs", [])[:4]
                d["value_score"] = float(ai.get("value_score", d["value_score"]))
                d["ai_verdict"] = ai.get("ai_verdict", d["ai_verdict"])
        print(f"Gemini rated {len(rated_map)} {category} items.")
    except Exception as e:
        print(f"Gemini failed for {category}: {e}")

    ranked = sorted(candidates, key=lambda x: x["value_score"], reverse=True)
    return ranked[:TOP_PER_CATEGORY]


def main():
    existing_deals = []
    if DATA_PATH.exists():
        try:
            existing_deals = json.loads(DATA_PATH.read_text(encoding="utf-8")).get("deals", [])
        except Exception:
            existing_deals = []

    live_items = fetch_haravan()
    seen = {(d["store"], d["title"].lower()) for d in live_items}
    live_items.extend(fetch_xgear_html(seen))

    print(f"Total raw VN products scraped: {len(live_items)}")

    if not live_items:
        print("No live items scraped; preserving existing deals.json.")
        return

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None

    final_vn = []
    for cat in ("gpu", "monitor", "cpu", "memory"):
        cat_items = [d for d in live_items if d["category"] == cat]
        print(f"Found {len(cat_items)} {cat} products across stores.")
        if client and cat_items:
            top_20 = rate_category_with_gemini(client, cat, cat_items)
            time.sleep(1)
        else:
            top_20 = sorted(cat_items, key=lambda x: (x["value_score"], x["discount_pct"]), reverse=True)[:TOP_PER_CATEGORY]
        final_vn.extend(top_20)

    # Keep non-VN regions (US, EU) so switching regions stays populated
    preserved = [d for d in existing_deals if d.get("region") != "VN"]

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_vn + preserved,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_vn)} top VN items + {len(preserved)} preserved items to {DATA_PATH}.")


if __name__ == "__main__":
    main()
