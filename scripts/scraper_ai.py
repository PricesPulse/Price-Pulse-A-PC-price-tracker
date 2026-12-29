import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus
import requests
from google import genai
from google.genai import types

DATA_PATH = Path("data/deals.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}
TOP_PER_CATEGORY = 20

# ---------------- LIVE HARAVAN & SHOPIFY FEEDS (100% Real Store Products) ----------------
STOREFRONT_FEEDS = [
    # Vietnam (Haravan)
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "man-hinh", "cat": "monitor", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "ram-pc", "cat": "memory", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "man-hinh-may-tinh", "cat": "monitor", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "all", "cat": "auto", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "all", "cat": "auto", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "Xgear", "base": "https://xgear.net", "slug": "all", "cat": "auto", "pages": 4},
    # Philippines (Shopify)
    {"region": "PH", "min_price": 1_500, "store": "DataBlitz", "base": "https://ecommerce.datablitz.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "PC Express", "base": "https://pcx.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "DynaQuest PC", "base": "https://dynaquestpc.com", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "EasyPC", "base": "https://easypc.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    # India (Shopify)
    {"region": "IN", "min_price": 2_500, "store": "EliteHubs", "base": "https://elitehubs.com", "slug": "all", "cat": "auto", "pages": 5},
    # New Zealand (Shopify)
    {"region": "NZ", "min_price": 50, "store": "Computer Lounge", "base": "https://computerlounge.co.nz", "slug": "all", "cat": "auto", "pages": 5},
]

# ---------------- LIVE WOOCOMMERCE STORE API FEEDS ----------------
WOO_FEEDS = [
    {"region": "IN", "min_price": 2_500, "store": "PrimeABGB", "base": "https://www.primeabgb.com", "pages": 3},
    {"region": "MY", "min_price": 120, "store": "IdealTech", "base": "https://idealtech.com.my", "pages": 3},
]

# ---------------- LIVE DEAL AGGREGATOR RSS FEEDS ----------------
SLICKDEALS_FEEDS = [
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=rtx", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=radeon", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=gaming+monitor", "monitor"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ryzen", "cpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=nvme+ssd", "memory"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ebay+gpu", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=refurbished+monitor", "monitor"),
]

REGIONAL_RSS_FEEDS = [
    # Canada
    ("CA", "$", "https://forums.redflagdeals.com/feed/forum/9", [("Canada Computers", ["canada computers", "canadacomputers"]), ("Memory Express", ["memory express", "memoryexpress"]), ("Newegg Canada", ["newegg"]), ("Best Buy Canada", ["best buy", "bestbuy"]), ("Amazon Canada", ["amazon"])], "RedFlagDeals"),
    # UK
    ("UK", "£", "https://www.hotukdeals.com/rss/new", [("Scan UK", ["scan.co.uk"]), ("Overclockers UK", ["overclockers"]), ("CCL Computers", ["cclonline"]), ("Ebuyer", ["ebuyer"]), ("Currys", ["currys"]), ("eBay UK", ["ebay"]), ("Amazon UK", ["amazon"])], "HotUKDeals"),
    ("UK", "£", "https://www.hotukdeals.com/rss/hot", [("Scan UK", ["scan.co.uk"]), ("Overclockers UK", ["overclockers"]), ("Ebuyer", ["ebuyer"]), ("Currys", ["currys"]), ("eBay UK", ["ebay"]), ("Amazon UK", ["amazon"])], "HotUKDeals"),
    # EU (DE, FR, NL, ES)
    ("EU", "€", "https://www.mydealz.de/rss/new", [("Mindfactory", ["mindfactory"]), ("Caseking", ["caseking"]), ("Alternate", ["alternate"]), ("Computeruniverse", ["computeruniverse"]), ("Notebooksbilliger", ["notebooksbilliger", "nbb"]), ("Geizhals", ["geizhals"]), ("eBay DE", ["ebay"]), ("Amazon.de", ["amazon"])], "MyDealz EU"),
    ("EU", "€", "https://www.dealabs.com/rss/new", [("LDLC", ["ldlc"]), ("TopAchat", ["topachat"]), ("Materiel.net", ["materiel"]), ("Amazon.fr", ["amazon"]), ("PcComponentes", ["pccomponentes"])], "Dealabs FR"),
    ("EU", "€", "https://nl.pepper.com/rss/new", [("Megekko", ["megekko"]), ("Azerty", ["azerty"]), ("Alternate.nl", ["alternate"]), ("Amazon NL", ["amazon"])], "Pepper NL"),
    ("EU", "€", "https://www.chollometro.com/rss/new", [("PcComponentes", ["pccomponentes"]), ("Amazon ES", ["amazon"])], "Chollometro ES"),
    # Poland
    ("PL", "zł", "https://www.pepper.pl/rss/new", [("x-kom", ["x-kom"]), ("Morele.net", ["morele"]), ("Komputronik", ["komputronik"]), ("Allegro", ["allegro"]), ("Amazon PL", ["amazon"])], "Pepper PL"),
    # Australia
    ("AU", "$", "https://www.ozbargain.com.au/cat/computing/feed", [("Scorptec", ["scorptec"]), ("PC Case Gear", ["pccasegear", "pccg"]), ("Umart", ["umart"]), ("Mwave", ["mwave"]), ("Centre Com", ["centrecom", "centre com"]), ("PLE Computers", ["ple.com.au"]), ("eBay AU", ["ebay"]), ("Amazon AU", ["amazon"])], "OzBargain"),
]


def to_float(val):
    try:
        return float(val) if val not in (None, "", "null") else 0.0
    except (ValueError, TypeError):
        return 0.0


def detect_condition(text):
    t = (text or "").lower()
    if any(k in t for k in ["refurb", "reconditioned", "open box", "open-box", "b-ware", "generalüberholt", "warehouse", "retoure", "renewed", "resigilat", "rozbaleno"]):
        return "refurbished"
    if any(k in t for k in ["[cũ]", "hàng cũ", "cũ ", "(cũ)", "used", "pre-owned", "gebraucht", "second hand", "2nd", "like new", "bekas", "usado", "używane"]):
        return "used"
    return "new"


def detect_category(title, default_cat="auto"):
    t = (title or "").lower().strip()
    if re.search(r"^(pc |bộ pc|bộ máy|máy bộ|máy chủ|combo |laptop)", t):
        return None
    bad_words = [
        "laptop", "notebook", "macbook", "máy tính xách tay", "arm ", "giá treo", "tay đỡ",
        "cáp ", "dây ", "cable", "tản nhiệt", "keo tản", "vệ sinh", "desk", "chair",
        "giá đỡ", "riser", "vỏ máy", "chuột ", "bàn phím", "tai nghe", "mouse", "keyboard",
        "ghế ", "balo", "túi ", "lót chuột", "soundbar", "speaker", "webcam", "prebuilt",
        "desktop pc", "gaming pc", "mini pc", "all-in-one", "mainboard", "bo mạch",
        "máy chủ", "server", "hdd ", "nas ", "aio ", "cooler", "mousepad", "mouse pad"
    ]
    if any(b in t for b in bad_words):
        return None

    if any(k in t for k in ["màn hình", "man hinh", "monitor", "qd-oled", "ultragear", "odyssey"]):
        return "monitor"
    if any(k in t for k in ["card màn hình", "card man hinh", "card đồ họa", "grafikkarte", "graphics card", "vga", "rtx", "gtx", "radeon", "rx 6", "rx 7", "rx 9"]):
        return "gpu"
    if any(k in t for k in ["cpu ", "vi xử lý", "processor", "prozessor", "ryzen ", "core i3", "core i5", "core i7", "core i9", "core ultra"]):
        return "cpu"
    if any(k in t for k in ["ddr4", "ddr5", "ssd ", "nvme", "ram pc", "ổ cứng ssd", "arbeitsspeicher", "memory module"]):
        return "memory"

    if default_cat in ("gpu", "monitor", "cpu", "memory"):
        return default_cat
    return None


def base_score(price, compare):
    discount_pct = round((1 - (price / compare)) * 100) if compare > price > 0 else 0
    return discount_pct, round(min(9.2, 6.5 + (discount_pct * 0.12)), 1)


def fix_img_url(img_url):
    if not img_url:
        return ""
    if img_url.startswith("//"):
        return "https:" + img_url
    if img_url.startswith("http://"):
        return "https://" + img_url[len("http://"):]
    return img_url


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


def extract_rss_image(entry, desc):
    for child in entry:
        tag = child.tag.lower()
        if "thumbnail" in tag or "content" in tag or "enclosure" in tag:
            u = child.attrib.get("url") or ""
            if u.startswith("http") or u.startswith("//"):
                return fix_img_url(u)
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', desc or "", re.IGNORECASE)
    return fix_img_url(m.group(1)) if m else ""


# ---------------- 1. HARAVAN / SHOPIFY REAL SCRAPER ----------------
def fetch_storefront_feeds():
    by_region = {}
    seen = set()
    for src in STOREFRONT_FEEDS:
        reg = src["region"]
        for page in range(1, src["pages"] + 1):
            url = f"{src['base']}/collections/{src['slug']}/products.json?limit=50&page={page}"
            if src["slug"] == "all" and reg in ("PH", "IN", "NZ"):
                url = f"{src['base']}/products.json?limit=50&page={page}"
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
                    if not variants or variants[0].get("available") is False:
                        continue
                    price = to_float(variants[0].get("price"))
                    compare = to_float(variants[0].get("compare_at_price"))
                    if price < src["min_price"]:
                        continue
                    key = (reg, src["store"], title.lower())
                    if key in seen:
                        continue
                    seen.add(key)

                    discount_pct, score = base_score(price, compare)
                    images = p.get("images") or []
                    by_region.setdefault(reg, []).append({
                        "id": f"{reg.lower()}-{src['store'].lower().replace(' ', '')}-{cat}-{p.get('id')}",
                        "region": reg,
                        "store": src["store"],
                        "category": cat,
                        "condition": detect_condition(title),
                        "title": title,
                        "price": round(price, 2) if reg == "NZ" else int(round(price)),
                        "original_price": (round(compare, 2) if reg == "NZ" else int(round(compare))) if compare > price else 0,
                        "discount_pct": discount_pct,
                        "specs": [],
                        "value_score": score,
                        "ai_verdict": f"{discount_pct}% off at {src['store']}." if discount_pct > 0 else f"Listed at {src['store']}.",
                        "image": fix_img_url(images[0].get("src", "") if images else ""),
                        "url": build_product_url(src["base"], p, title),
                    })
            except Exception as e:
                print(f"Storefront error {url}: {e}")
                break
    return by_region


# ---------------- 2. WOOCOMMERCE STORE API SCRAPER (IN, MY) ----------------
def fetch_woo_feeds():
    by_region = {}
    seen = set()
    for src in WOO_FEEDS:
        reg = src["region"]
        for page in range(1, src["pages"] + 1):
            url = f"{src['base']}/wp-json/wc/store/products?per_page=50&page={page}"
            try:
                resp = requests.get(url, headers=HEADERS, timeout=15)
                if resp.status_code != 200 or "application/json" not in resp.headers.get("Content-Type", ""):
                    break
                products = resp.json()
                if not isinstance(products, list) or not products:
                    break
                for p in products:
                    if not p.get("is_in_stock", True):
                        continue
                    title = (p.get("name") or "").strip()
                    cat = detect_category(title, "auto")
                    if not cat:
                        continue
                    prices = p.get("prices") or {}
                    divisor = 10 ** int(prices.get("currency_minor_unit") or 0)
                    price = to_float(prices.get("price")) / divisor
                    compare = to_float(prices.get("regular_price")) / divisor
                    if price < src["min_price"]:
                        continue
                    key = (reg, src["store"], title.lower())
                    if key in seen:
                        continue
                    seen.add(key)

                    discount_pct, score = base_score(price, compare)
                    images = p.get("images") or []
                    by_region.setdefault(reg, []).append({
                        "id": f"{reg.lower()}-{src['store'].lower()}-{cat}-{p.get('id')}",
                        "region": reg,
                        "store": src["store"],
                        "category": cat,
                        "condition": detect_condition(title),
                        "title": title,
                        "price": int(round(price)),
                        "original_price": int(round(compare)) if compare > price else 0,
                        "discount_pct": discount_pct,
                        "specs": [],
                        "value_score": score,
                        "ai_verdict": f"{discount_pct}% off at {src['store']}." if discount_pct > 0 else f"Listed at {src['store']}.",
                        "image": fix_img_url(images[0].get("src", "") if images else ""),
                        "url": p.get("permalink") or src["base"],
                    })
            except Exception as e:
                print(f"WooCommerce error {url}: {e}")
                break
    return by_region


# ---------------- 3. RSS DEAL AGGREGATORS (US, CA, UK, EU, PL, AU) ----------------
def match_store(text, store_rules, fallback):
    t = text.lower()
    for name, keys in store_rules:
        if any(k in t for k in keys):
            return name
    return fallback


def fetch_us_slickdeals():
    items, seen = [], set()
    us_rules = [("eBay", ["ebay"]), ("Amazon US", ["amazon"]), ("Newegg", ["newegg"]), ("Best Buy", ["best buy", "bestbuy"]), ("Micro Center", ["micro center", "microcenter"]), ("B&H Photo", ["b&h"]), ("Woot", ["woot"])]
    for feed_url, default_cat in SLICKDEALS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item")[:20]:
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
                cat = detect_category(title, default_cat)
                pm = re.search(r"\$([\d,]+(?:\.\d{2})?)", title)
                if not title or not link or not cat or not pm:
                    continue
                price = float(pm.group(1).replace(",", ""))
                if price < 25 or price > 3500 or title.lower() in seen:
                    continue
                seen.add(title.lower())
                store = match_store(title + " " + desc, us_rules, "Slickdeals")
                items.append({
                    "id": f"us-sd-{cat}-{abs(hash(link)) % 1000000}",
                    "region": "US",
                    "store": store,
                    "category": cat,
                    "condition": detect_condition(title + " " + desc),
                    "title": re.sub(r"\s*\$[\d,]+(?:\.\d{2})?.*$", "", title).strip() or title,
                    "price": round(price, 2),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.3,
                    "ai_verdict": f"Live US deal at {store}.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"Slickdeals error {feed_url}: {e}")
    return items


def fetch_regional_rss():
    by_region = {}
    seen = set()
    for region, sym, feed_url, rules, fallback_store in REGIONAL_RSS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200 or ("<rss" not in resp.text.lower() and "<feed" not in resp.text.lower()):
                continue
            root = ET.fromstring(resp.content)
            # Support both RSS <item> and Atom <entry> (RedFlagDeals)
            entries = root.findall(".//item") or [el for el in root.iter() if el.tag.lower().endswith("entry")]

            for entry in entries:
                title = ""
                link = ""
                desc = ""
                for child in entry:
                    tag = child.tag.lower().split("}")[-1]
                    if tag == "title" and not title:
                        title = (child.text or "").strip()
                    elif tag == "link":
                        href = child.attrib.get("href")
                        link = (href or child.text or "").strip()
                    elif tag in ("description", "content", "summary") and not desc:
                        desc = child.text or ""

                cat = detect_category(title, "auto")
                if not title or not link or not cat:
                    continue

                esc = re.escape(sym)
                pm = re.search(rf"([\d.,]+)\s*{esc}|{esc}\s*([\d.,]+)", title)
                if not pm:
                    continue
                raw = (pm.group(1) or pm.group(2)).strip()
                if "," in raw and "." in raw:
                    raw = raw.replace(".", "").replace(",", ".") if raw.rfind(",") > raw.rfind(".") else raw.replace(",", "")
                elif "," in raw:
                    raw = raw.replace(",", ".") if len(raw.split(",")[-1]) <= 2 else raw.replace(",", "")
                elif "." in raw and len(raw.split(".")[-1]) == 3:
                    raw = raw.replace(".", "")

                try:
                    price = float(raw)
                except ValueError:
                    continue
                if price < 25 or price > 15000 or (region, title.lower()) in seen:
                    continue
                seen.add((region, title.lower()))

                if "ozbargain.com.au/node/" in link:
                    node_id = link.rstrip("/").split("/")[-1]
                    try:
                        r = requests.head(f"https://www.ozbargain.com.au/goto/{node_id}", headers=HEADERS, allow_redirects=True, timeout=6)
                        if r.url and "ozbargain.com.au" not in r.url:
                            link = r.url
                    except Exception:
                        pass

                store = match_store(title + " " + desc, rules, fallback_store)
                by_region.setdefault(region, []).append({
                    "id": f"{region.lower()}-rss-{cat}-{abs(hash(link)) % 1000000}",
                    "region": region,
                    "store": store,
                    "category": cat,
                    "condition": detect_condition(title + " " + desc),
                    "title": title,
                    "price": round(price, 2),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.3,
                    "ai_verdict": f"Live {region} hardware deal at {store}.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"RSS error {feed_url}: {e}")
    return by_region


# ---------------- GEMINI AI RANKER ----------------
def rate_bucket_with_gemini(client, region, category, items):
    if not items:
        return []
    candidates = sorted(items, key=lambda x: (x["discount_pct"], x["value_score"]), reverse=True)[:40]

    if client:
        batch = candidates[:20]
        payload = [
            {
                "id": d["id"],
                "store": d["store"],
                "condition": d["condition"],
                "title": d["title"],
                "price": d["price"],
                "discount_pct": d["discount_pct"],
            }
            for d in batch
        ]
        prompt = (
            f"You are a PC hardware value expert evaluating REAL {category.upper()} listings in {region}.\n"
            "Return a JSON array for EVERY item with keys:\n"
            "- id (exact string)\n"
            "- specs (array of up to 4 short spec tags, e.g. ['27\" IPS', '180Hz', '1440p'])\n"
            "- value_score (number 1.0 to 10.0 judging price-to-performance in that market)\n"
            "- ai_verdict (1 short English sentence)\n\n"
            f"Items:\n{json.dumps(payload, ensure_ascii=False)}"
        )
        try:
            resp = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2),
            )
            raw = re.sub(r"^```json|```$", "", resp.text.strip(), flags=re.MULTILINE).strip()
            rated_map = {item["id"]: item for item in json.loads(raw)}
            for d in batch:
                if d["id"] in rated_map:
                    ai = rated_map[d["id"]]
                    d["specs"] = ai.get("specs", [])[:4]
                    d["value_score"] = float(ai.get("value_score", d["value_score"]))
                    d["ai_verdict"] = ai.get("ai_verdict", d["ai_verdict"])
            print(f"Gemini rated {len(rated_map)} real {region}/{category} items.")
            time.sleep(1)
        except Exception as e:
            print(f"Gemini failed for {region}/{category}: {e}")

    return sorted(candidates, key=lambda x: x["value_score"], reverse=True)[:TOP_PER_CATEGORY]


def main():
    storefront_by_reg = fetch_storefront_feeds()
    woo_by_reg = fetch_woo_feeds()
    us_live = fetch_us_slickdeals()
    rss_by_region = fetch_regional_rss()

    # Merge ONLY real scraped deals per region (zero fake cloned items!)
    all_by_region = {}
    for reg, items in storefront_by_reg.items():
        all_by_region.setdefault(reg, []).extend(items)
    for reg, items in woo_by_reg.items():
        all_by_region.setdefault(reg, []).extend(items)
    if us_live:
        all_by_region.setdefault("US", []).extend(us_live)
    for reg, items in rss_by_region.items():
        all_by_region.setdefault(reg, []).extend(items)

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None

    final_deals = []
    for reg, pool in sorted(all_by_region.items()):
        print(f"Region {reg}: {len(pool)} real scraped products")
        for cat in ("gpu", "monitor", "cpu", "memory"):
            cat_pool = [d for d in pool if d["category"] == cat]
            if cat_pool:
                final_deals.extend(rate_bucket_with_gemini(client, reg, cat, cat_pool))

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_deals,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_deals)} 100% REAL deals across {len(all_by_region)} live regions.")


if __name__ == "__main__":
    main()
