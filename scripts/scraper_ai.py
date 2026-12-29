import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
import requests
from google import genai
from google.genai import types

DATA_PATH = Path("data/deals.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"
}

# Haravan-powered Vietnam PC stores expose public JSON product feeds
HARAVAN_SOURCES = [
    {
        "store": "GearVN",
        "region": "VN",
        "category": "monitor",
        "url": "https://gearvn.com/collections/man-hinh-may-tinh/products.json?limit=15",
        "base": "https://gearvn.com",
    },
    {
        "store": "GearVN",
        "region": "VN",
        "category": "gpu",
        "url": "https://gearvn.com/collections/vga-card-man-hinh/products.json?limit=15",
        "base": "https://gearvn.com",
    },
    {
        "store": "TinHocNgoiSao",
        "region": "VN",
        "category": "gpu",
        "url": "https://tinhocngoisao.com/collections/vga-card-man-hinh/products.json?limit=15",
        "base": "https://tinhocngoisao.com",
    },
    {
        "store": "TinHocNgoiSao",
        "region": "VN",
        "category": "monitor",
        "url": "https://tinhocngoisao.com/collections/man-hinh-may-tinh/products.json?limit=15",
        "base": "https://tinhocngoisao.com",
    },
]


def fetch_haravan_deals():
    scraped = []
    for src in HARAVAN_SOURCES:
        try:
            resp = requests.get(src["url"], headers=HEADERS, timeout=15)
            if resp.status_code != 200:
                print(f"Skipping {src['store']} ({src['category']}): HTTP {resp.status_code}")
                continue
            products = resp.json().get("products", [])
            for p in products:
                variants = p.get("variants") or []
                if not variants:
                    continue
                v = variants[0]
                price = float(v.get("price") or 0)
                compare = float(v.get("compare_at_price") or 0)

                # Keep discounted items with valid prices
                if price <= 0 or compare <= price:
                    continue

                discount_pct = round((1 - (price / compare)) * 100)
                if discount_pct < 3:
                    continue

                images = p.get("images") or []
                img_url = images[0].get("src", "") if images else ""
                handle = p.get("handle", "")
                product_url = f"{src['base']}/products/{handle}" if handle else src["base"]

                scraped.append({
                    "id": f"{src['store'].lower()}-{p.get('id')}",
                    "region": src["region"],
                    "store": src["store"],
                    "category": src["category"],
                    "title": p.get("title", "").strip(),
                    "price": int(price),
                    "original_price": int(compare),
                    "discount_pct": discount_pct,
                    "specs": [],
                    "value_score": round(min(9.8, 6.5 + (discount_pct / 10.0)), 1),
                    "ai_verdict": f"{discount_pct}% off regular {src['store']} retail price.",
                    "image": img_url,
                    "url": product_url,
                })
        except Exception as e:
            print(f"Error fetching {src['url']}: {e}")
    return scraped


def enrich_with_gemini(deals):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or not deals:
        print("No GEMINI_API_KEY or no new deals; using formula fallback.")
        return deals

    # Rate top 20 steepest discounts with Gemini to stay fast and within free-tier quota
    top_batch = sorted(deals, key=lambda x: x["discount_pct"], reverse=True)[:20]
    summary_input = [
        {
            "id": d["id"],
            "title": d["title"],
            "category": d["category"],
            "price_vnd": d["price"],
            "original_price_vnd": d["original_price"],
            "discount_pct": d["discount_pct"],
        }
        for d in top_batch
    ]

    prompt = (
        "You are a PC hardware value analyst. For each product below, return a JSON array of objects "
        "with keys: id (string), specs (array of up to 4 short spec tags like '27\" IPS', '180Hz', '16GB GDDR7'), "
        "value_score (number from 1.0 to 10.0 judging price-to-performance in Vietnam + discount), "
        "and ai_verdict (1 short English sentence explaining why it's good or mediocre value).\n\n"
        f"Products:\n{json.dumps(summary_input, ensure_ascii=False)}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2,
            ),
        )
        raw_text = re.sub(r"^```json|```$", "", response.text.strip(), flags=re.MULTILINE).strip()
        ai_results = {item["id"]: item for item in json.loads(raw_text)}

        for d in deals:
            if d["id"] in ai_results:
                ai = ai_results[d["id"]]
                d["specs"] = ai.get("specs", [])[:4]
                d["value_score"] = float(ai.get("value_score", d["value_score"]))
                d["ai_verdict"] = ai.get("ai_verdict", d["ai_verdict"])
        print(f"Gemini enriched {len(ai_results)} deals successfully.")
    except Exception as e:
        print(f"Gemini enrichment failed (using fallback scores): {e}")

    return deals


def main():
    existing_deals = []
    if DATA_PATH.exists():
        try:
            existing_deals = json.loads(DATA_PATH.read_text(encoding="utf-8")).get("deals", [])
        except Exception:
            existing_deals = []

    live_vn = fetch_haravan_deals()
    print(f"Fetched {len(live_vn)} live discounted VN deals.")

    if live_vn:
        live_vn = enrich_with_gemini(live_vn)
        # Keep non-Haravan deals (US, EU, Xgear, Shopee) + replace GearVN/TinHocNgoiSao with fresh ones
        preserved = [d for d in existing_deals if d.get("store") not in ("GearVN", "TinHocNgoiSao")]
        final_deals = live_vn + preserved
    else:
        print("Live fetch returned 0 items (likely rate-limited); keeping existing deals.")
        final_deals = existing_deals

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_deals,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_deals)} total deals to {DATA_PATH}.")


if __name__ == "__main__":
    main()
