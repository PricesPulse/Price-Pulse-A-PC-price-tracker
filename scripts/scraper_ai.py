import json
import os
import re
import time
import xml.etree.ElementTree as ET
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
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "man-hinh", "cat": "monitor", "pages": 4},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "ram-pc", "cat": "memory", "pages": 2},
    {"store": "GearVN", "base": "https://gearvn.com", "slug": "all", "cat": "auto", "pages": 4},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 4},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "man-hinh-may-tinh", "cat": "monitor", "pages": 4},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "all", "cat": "auto", "pages": 5},
    {"store": "Xgear", "base": "https://xgear.net", "slug": "all", "cat": "auto", "pages": 4},
]

SLICKDEALS_FEEDS = [
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=rtx", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=radeon", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=gaming+monitor", "monitor"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=oled+monitor", "monitor"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ryzen", "cpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=nvme+ssd", "memory"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ddr5+ram", "memory"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ebay+gpu", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=refurbished+monitor", "monitor"),
]

MYDEALZ_FEEDS = [
    "https://www.mydealz.de/rss/new",
    "https://www.mydealz.de/rss/hot",
]

US_EU_BASELINE = [
    # US - GPUs
    {"id": "us-ebay-gpu-1", "region": "US", "store": "eBay", "category": "gpu", "condition": "used", "title": "NVIDIA GeForce RTX 4070 Super 12GB GDDR6X (Tested Working)", "price": 469.00, "original_price": 599.99, "discount_pct": 22, "specs": ["12GB GDDR6X", "RTX 4070S", "DLSS 3.5", "Tested"], "value_score": 9.3, "ai_verdict": "Strong 1440p raster & ray-tracing value on the used eBay market.", "image": "", "url": "https://www.ebay.com/sch/i.html?_nkw=rtx+4070+super&LH_BIN=1&LH_ItemCondition=3000"},
    {"id": "us-ebay-gpu-2", "region": "US", "store": "eBay", "category": "gpu", "condition": "refurbished", "title": "ZOTAC GAMING GeForce RTX 4070 Ti 12GB Trinity OC (Certified Refurbished)", "price": 549.99, "original_price": 799.99, "discount_pct": 31, "specs": ["12GB GDDR6X", "Triple Fan", "2-Yr Warranty", "Refurb"], "value_score": 9.2, "ai_verdict": "Manufacturer-refurbished 4070 Ti with warranty well below original MSRP.", "image": "", "url": "https://www.ebay.com/sch/i.html?_nkw=rtx+4070+ti+refurbished&LH_BIN=1&LH_ItemCondition=2000"},
    {"id": "us-ebay-gpu-3", "region": "US", "store": "eBay", "category": "gpu", "condition": "used", "title": "AMD Radeon RX 7800 XT 16GB GDDR6 Gaming Graphics Card", "price": 389.00, "original_price": 499.99, "discount_pct": 22, "specs": ["16GB GDDR6", "RDNA 3", "1440p Ultra", "Used"], "value_score": 9.4, "ai_verdict": "Unbeatable 16GB VRAM price-per-dollar for 1440p gaming on eBay.", "image": "", "url": "https://www.ebay.com/sch/i.html?_nkw=rx+7800+xt&LH_BIN=1&LH_ItemCondition=3000"},
    {"id": "us-newegg-gpu-1", "region": "US", "store": "Newegg", "category": "gpu", "condition": "new", "title": "MSI Ventus 2X GeForce RTX 5070 12GB GDDR7 OC", "price": 549.99, "original_price": 599.99, "discount_pct": 8, "specs": ["12GB GDDR7", "DLSS 4", "PCIe 5.0", "New"], "value_score": 8.9, "ai_verdict": "Solid MSRP-under-cut on brand new Blackwell 1440p card.", "image": "", "url": "https://www.newegg.com/p/pl?d=RTX+5070"},
    {"id": "us-amz-gpu-1", "region": "US", "store": "Amazon", "category": "gpu", "condition": "new", "title": "Sapphire PULSE AMD Radeon RX 9070 XT 16GB GDDR6", "price": 599.99, "original_price": 679.99, "discount_pct": 12, "specs": ["16GB GDDR6", "RDNA 4", "FSR 4", "Triple Fan"], "value_score": 9.3, "ai_verdict": "Flagship-tier 1440p/4K raster performance at $80 off list.", "image": "", "url": "https://www.amazon.com/s?k=RX+9070+XT"},
    {"id": "us-mc-gpu-1", "region": "US", "store": "Micro Center", "category": "gpu", "condition": "new", "title": "ASRock Challenger Radeon RX 9060 XT 16GB GDDR6", "price": 349.99, "original_price": 399.99, "discount_pct": 13, "specs": ["16GB GDDR6", "Dual Fan", "1440p", "New"], "value_score": 9.1, "ai_verdict": "Best budget 16GB brand-new GPU deal under $350.", "image": "", "url": "https://www.microcenter.com/search/search_results.aspx?Ntt=RX+9060+XT"},
    # US - Monitors
    {"id": "us-ebay-mon-1", "region": "US", "store": "eBay", "category": "monitor", "condition": "refurbished", "title": "Acer Nitro XV272U 27\" WQHD 180Hz IPS Gaming Monitor (Acer Certified Refurbished)", "price": 149.99, "original_price": 299.99, "discount_pct": 50, "specs": ["27\" IPS", "1440p", "180Hz", "2-Yr Warranty"], "value_score": 9.6, "ai_verdict": "Certified refurb direct from Acer at 50% off with 2-year warranty.", "image": "", "url": "https://www.ebay.com/sch/i.html?_nkw=Acer+Nitro+XV272U+refurbished&LH_BIN=1"},
    {"id": "us-woot-mon-1", "region": "US", "store": "Woot", "category": "monitor", "condition": "refurbished", "title": "LG UltraGear 27\" OLED QHD 240Hz 0.03ms Gaming Monitor (Factory Reconditioned)", "price": 479.99, "original_price": 849.99, "discount_pct": 44, "specs": ["27\" OLED", "1440p", "240Hz", "0.03ms"], "value_score": 9.5, "ai_verdict": "OLED 240Hz panel under $500 via Amazon's Woot outlet.", "image": "", "url": "https://computers.woot.com"},
    {"id": "us-bb-mon-1", "region": "US", "store": "BestBuy", "category": "monitor", "condition": "new", "title": "Alienware AW2725DF 27\" QD-OLED 360Hz 1440p Gaming Monitor", "price": 629.99, "original_price": 899.99, "discount_pct": 30, "specs": ["27\" QD-OLED", "360Hz", "0.03ms", "1440p"], "value_score": 9.3, "ai_verdict": "Esports-grade 360Hz QD-OLED with $270 instant discount.", "image": "https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/monitors/alienware/aw2725df/spi/ng/monitor-alienware-aw2725df-black-relsize-500-ng.psd?fmt=jpg&wid=500&hei=367", "url": "https://www.bestbuy.com/site/searchpage.jsp?st=AW2725DF"},
    {"id": "us-bh-mon-1", "region": "US", "store": "B&H Photo", "category": "monitor", "condition": "new", "title": "MSI MAG 271QPX 27\" QD-OLED 240Hz 1440p Monitor", "price": 549.99, "original_price": 699.99, "discount_pct": 21, "specs": ["27\" QD-OLED", "240Hz", "HDMI 2.1", "USB-C"], "value_score": 9.2, "ai_verdict": "Great color accuracy and 240Hz OLED clarity at $150 off.", "image": "https://storage-asset.msi.com/global/picture/product/product_17041876033977d428d50fab631b53f23e198bdb87.webp", "url": "https://www.bhphotovideo.com/c/search?q=MSI+271QPX"},
    {"id": "us-ebay-mon-2", "region": "US", "store": "eBay", "category": "monitor", "condition": "used", "title": "Dell G2724D 27\" QHD 165Hz Fast IPS Gaming Monitor (Used)", "price": 135.00, "original_price": 249.99, "discount_pct": 46, "specs": ["27\" Fast IPS", "1440p", "165Hz", "Used"], "value_score": 8.9, "ai_verdict": "Reliable 1440p IPS workhorse for budget builds under $140.", "image": "", "url": "https://www.ebay.com/sch/i.html?_nkw=Dell+G2724D&LH_BIN=1&LH_ItemCondition=3000"},
    # US - CPUs & Memory
    {"id": "us-amz-cpu-1", "region": "US", "store": "Amazon", "category": "cpu", "condition": "new", "title": "AMD Ryzen 7 9800X3D 8-Core 16-Thread AM5 Gaming CPU", "price": 439.00, "original_price": 479.00, "discount_pct": 8, "specs": ["8C / 16T", "3D V-Cache", "AM5", "New"], "value_score": 9.2, "ai_verdict": "Fastest gaming processor on the market discounted below MSRP.", "image": "https://www.amd.com/content/dam/amd/en/images/products/processors/ryzen/2900400-ryzen-7-9800x3d-product.jpg", "url": "https://www.amazon.com/s?k=9800X3D"},
    {"id": "us-ebay-cpu-1", "region": "US", "store": "eBay", "category": "cpu", "condition": "used", "title": "AMD Ryzen 7 7800X3D 8-Core AM5 Processor (Used - Clean Pull)", "price": 299.00, "original_price": 449.00, "discount_pct": 33, "specs": ["8C / 16T", "3D V-Cache", "AM5", "Used"], "value_score": 9.4, "ai_verdict": "Elite gaming FPS per dollar under $300 on the used market.", "image": "https://www.amd.com/content/dam/amd/en/images/products/processors/ryzen/2505503-ryzen-7-7800x3d-front.jpg", "url": "https://www.ebay.com/sch/i.html?_nkw=7800X3D&LH_BIN=1&LH_ItemCondition=3000"},
    {"id": "us-newegg-mem-1", "region": "US", "store": "Newegg", "category": "memory", "condition": "new", "title": "TEAMGROUP T-Create Expert 32GB (2x16GB) DDR5 6000 CL30", "price": 84.99, "original_price": 109.99, "discount_pct": 23, "specs": ["32GB DDR5", "6000 MT/s", "CL30", "EXPO/XMP"], "value_score": 9.3, "ai_verdict": "Sweet-spot low-latency AM5/Intel DDR5 kit at a steep discount.", "image": "", "url": "https://www.newegg.com/p/pl?d=DDR5+6000+CL30+32GB"},
    {"id": "us-ebay-mem-1", "region": "US", "store": "eBay", "category": "memory", "condition": "refurbished", "title": "Samsung 990 PRO 2TB PCIe 4.0 NVMe M.2 SSD (Geek Squad Certified Refurbished)", "price": 124.99, "original_price": 189.99, "discount_pct": 34, "specs": ["2TB NVMe", "7450 MB/s", "PCIe 4.0", "Refurb"], "value_score": 9.2, "ai_verdict": "Flagship Gen4 DRAM NVMe drive at budget-tier 2TB pricing.", "image": "https://images.samsung.com/is/image/samsung/p6pim/us/mz-v9p2t0b-am/gallery/us-990pro-nvme-m2-ssd-mz-v9p2t0b-am-551141316?$720_576_PNG$", "url": "https://www.ebay.com/sch/i.html?_nkw=Samsung+990+Pro+2TB+refurbished&LH_BIN=1"},

    # EU - GPUs, Monitors, CPUs, Memory
    {"id": "eu-mf-gpu-1", "region": "EU", "store": "Mindfactory", "category": "gpu", "condition": "new", "title": "Sapphire PULSE Radeon RX 9070 XT 16GB GDDR6", "price": 629.00, "original_price": 699.00, "discount_pct": 10, "specs": ["16GB GDDR6", "RDNA 4", "Triple Fan", "New"], "value_score": 9.3, "ai_verdict": "Top EU price-per-frame GPU in the 600 EUR bracket.", "image": "", "url": "https://www.mindfactory.de/search_result.php?search_query=RX+9070+XT"},
    {"id": "eu-ck-gpu-1", "region": "EU", "store": "Caseking", "category": "gpu", "condition": "new", "title": "ASUS DUAL GeForce RTX 5060 Ti OC 16GB GDDR7", "price": 449.00, "original_price": 499.00, "discount_pct": 10, "specs": ["16GB GDDR7", "DLSS 4", "Dual Fan", "New"], "value_score": 8.9, "ai_verdict": "16GB VRAM Blackwell card discounted below 450 EUR.", "image": "", "url": "https://www.caseking.de/search?q=RTX+5060+Ti+16GB"},
    {"id": "eu-ebay-gpu-1", "region": "EU", "store": "eBay DE", "category": "gpu", "condition": "used", "title": "NVIDIA GeForce RTX 4070 12GB Founders / Custom (Gebraucht)", "price": 419.00, "original_price": 599.00, "discount_pct": 30, "specs": ["12GB GDDR6X", "DLSS 3.5", "200W TDP", "Used"], "value_score": 9.1, "ai_verdict": "Efficient 1440p GPU with 30% used savings on eBay Germany.", "image": "", "url": "https://www.ebay.de/sch/i.html?_nkw=RTX+4070&LH_BIN=1&LH_ItemCondition=3000"},
    {"id": "eu-amz-gpu-1", "region": "EU", "store": "Amazon DE", "category": "gpu", "condition": "refurbished", "title": "XFX Speedster QICK 319 Radeon RX 7800 XT 16GB (Amazon Warehouse / Retoure)", "price": 415.00, "original_price": 519.00, "discount_pct": 20, "specs": ["16GB GDDR6", "RDNA 3", "Triple Fan", "Refurb"], "value_score": 9.0, "ai_verdict": "Open-box Warehouse deal with full Amazon EU return protection.", "image": "", "url": "https://www.amazon.de/s?k=RX+7800+XT"},
    {"id": "eu-alt-mon-1", "region": "EU", "store": "Alternate", "category": "monitor", "condition": "new", "title": "LG UltraGear 27GS85Q-B 27\" Nano IPS QHD 180Hz Gaming Monitor", "price": 249.00, "original_price": 349.00, "discount_pct": 29, "specs": ["27\" Nano IPS", "1440p", "180Hz", "1ms"], "value_score": 9.4, "ai_verdict": "Sharp Nano IPS 180Hz panel at nearly 30% off in Europe.", "image": "", "url": "https://www.alternate.de/listing.xhtml?q=27GS85Q"},
    {"id": "eu-amz-mon-1", "region": "EU", "store": "Amazon DE", "category": "monitor", "condition": "new", "title": "MSI MAG 271QPX QD-OLED 27\" WQHD 240Hz Gaming Monitor", "price": 569.00, "original_price": 749.00, "discount_pct": 24, "specs": ["27\" QD-OLED", "240Hz", "0.03ms", "1440p"], "value_score": 9.3, "ai_verdict": "Strong EU OLED price drop saving 180 EUR.", "image": "https://storage-asset.msi.com/global/picture/product/product_17041876033977d428d50fab631b53f23e198bdb87.webp", "url": "https://www.amazon.de/s?k=MSI+271QPX"},
    {"id": "eu-ebay-mon-1", "region": "EU", "store": "eBay DE", "category": "monitor", "condition": "refurbished", "title": "AOC Q27G3XMN 27\" Mini-LED QHD 180Hz HDR1000 (B-Ware / Refurbished)", "price": 229.00, "original_price": 329.00, "discount_pct": 30, "specs": ["27\" Mini-LED", "HDR1000", "180Hz", "Refurb"], "value_score": 9.5, "ai_verdict": "True local-dimming HDR1000 monitor at entry-level IPS pricing.", "image": "", "url": "https://www.ebay.de/sch/i.html?_nkw=AOC+Q27G3XMN&LH_BIN=1"},
    {"id": "eu-mf-cpu-1", "region": "EU", "store": "Mindfactory", "category": "cpu", "condition": "new", "title": "AMD Ryzen 7 9800X3D 8x 4.70GHz So.AM5 WOF", "price": 479.00, "original_price": 529.00, "discount_pct": 9, "specs": ["8C / 16T", "AM5", "3D V-Cache", "New"], "value_score": 9.1, "ai_verdict": "Top gaming CPU in Europe discounted below launch price.", "image": "https://www.amd.com/content/dam/amd/en/images/products/processors/ryzen/2900400-ryzen-7-9800x3d-product.jpg", "url": "https://www.mindfactory.de/search_result.php?search_query=9800X3D"},
    {"id": "eu-ebay-cpu-1", "region": "EU", "store": "eBay DE", "category": "cpu", "condition": "used", "title": "AMD Ryzen 5 7600X 6-Core AM5 Prozessor (Gebraucht)", "price": 149.00, "original_price": 229.00, "discount_pct": 35, "specs": ["6C / 12T", "AM5", "5.3 GHz", "Used"], "value_score": 9.0, "ai_verdict": "Great cheap entry onto the upgradable AM5 platform.", "image": "", "url": "https://www.ebay.de/sch/i.html?_nkw=Ryzen+7600X&LH_BIN=1&LH_ItemCondition=3000"},
    {"id": "eu-cyber-mem-1", "region": "EU", "store": "Cyberport", "category": "memory", "condition": "new", "title": "WD_BLACK SN850X 2TB NVMe SSD PCIe 4.0 M.2", "price": 129.00, "original_price": 179.00, "discount_pct": 28, "specs": ["2TB NVMe", "7300 MB/s", "PCIe 4.0", "New"], "value_score": 9.2, "ai_verdict": "High-endurance 2TB gaming SSD well below normal EU pricing.", "image": "", "url": "https://www.cyberport.de/suche.html?query=SN850X+2TB"},
]


def to_float(val):
    try:
        return float(val) if val not in (None, "", "null") else 0.0
    except (ValueError, TypeError):
        return 0.0


def detect_condition(text):
    t = (text or "").lower()
    if any(k in t for k in ["refurb", "reconditioned", "open box", "open-box", "b-ware", "generalüberholt", "warehouse", "retoure", "renewed"]):
        return "refurbished"
    if any(k in t for k in ["used", "pre-owned", "gebraucht", "second hand"]):
        return "used"
    return "new"


def detect_category(title, default_cat="auto"):
    t = (title or "").lower().strip()
    if re.search(r"^(pc |bộ pc|bộ máy|máy bộ|combo |laptop)", t):
        return None
    bad_words = [
        "laptop", "notebook", "macbook", "máy tính xách tay", "arm ", "giá treo", "tay đỡ",
        "cáp ", "dây ", "cable", "tản nhiệt", "keo tản", "vệ sinh", "desk", "chair",
        "giá đỡ", "riser", "vỏ máy", "chuột ", "bàn phím", "tai nghe", "mouse", "keyboard",
        "ghế ", "balo", "túi ", "lót chuột", "soundbar", "speaker", "webcam", "prebuilt",
        "desktop pc", "gaming pc", "mini pc", "all-in-one"
    ]
    if any(b in t for b in bad_words):
        return None

    if default_cat in ("gpu", "monitor", "cpu", "memory"):
        return default_cat

    if any(k in t for k in ["card màn hình", "card man hinh", "card đồ họa", "grafikkarte", "vga", "rtx ", "rtx4", "rtx5", "gtx", "radeon", "rx 6", "rx 7", "rx 9"]):
        return "gpu"
    if any(k in t for k in ["màn hình", "man hinh", "monitor", "oled", "qd-oled", "ultragear", "odyssey"]):
        return "monitor"
    if any(k in t for k in ["cpu ", "vi xử lý", "prozessor", "ryzen ", "core i3", "core i5", "core i7", "core i9", "core ultra"]):
        return "cpu"
    if any(k in t for k in ["ddr4", "ddr5", "ssd ", "nvme", "ổ cứng", "arbeitsspeicher"]):
        return "memory"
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


def fetch_bing_image(query):
    try:
        clean_q = " ".join(re.sub(r"\([^)]*\)", "", query).split()[:7])
        url = f"https://www.bing.com/images/async?q={quote_plus(clean_q)}&first=1&count=3&mmasync=1"
        r = requests.get(url, headers=HEADERS, timeout=8)
        if r.status_code != 200:
            return ""
        soup = BeautifulSoup(r.text, "html.parser")
        for img in soup.select("img.mimg"):
            src = img.get("src") or img.get("data-src") or ""
            if src.startswith("http"):
                return src
    except Exception:
        pass
    return ""


def resolve_missing_images(deals, vn_pool):
    # Index real scraped VN photos by chipset/model keywords for instant matching
    model_tokens = [
        "5070 ti", "5070", "5060 ti", "5060", "4070 super", "4070 ti", "4070",
        "9070 xt", "9060 xt", "7800 xt", "9800x3d", "7800x3d", "7600x",
        "27gs85q", "q27g3xmn", "xv272u", "g2724d", "sn850x", "ddr5", "oled"
    ]
    cat_fallback = {}
    for v in vn_pool:
        if v.get("image") and v["category"] not in cat_fallback:
            cat_fallback[v["category"]] = v["image"]

    bing_cache = {}
    for d in deals:
        if d.get("image"):
            continue
        t_low = d["title"].lower()

        # 1. Try matching an exact hardware model photo from our scraped VN pool
        matched = ""
        for tok in model_tokens:
            if tok in t_low:
                for v in vn_pool:
                    if v.get("image") and tok in v["title"].lower():
                        matched = v["image"]
                        break
            if matched:
                break

        # 2. Try Bing Image search for exact product photo
        if not matched:
            if d["title"] not in bing_cache:
                bing_cache[d["title"]] = fetch_bing_image(d["title"])
                time.sleep(0.25)
            matched = bing_cache[d["title"]]

        # 3. Last resort: clean category product photo instead of text box
        if not matched:
            matched = cat_fallback.get(d["category"], "")

        if matched:
            d["image"] = matched


# ---------------- VN SCRAPERS ----------------
def fetch_vn_haravan():
    items = []
    seen = set()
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
                    if not variants or variants[0].get("available") is False:
                        continue
                    price = to_float(variants[0].get("price"))
                    compare = to_float(variants[0].get("compare_at_price"))
                    if price < 300_000:
                        continue
                    key = (src["store"], title.lower())
                    if key in seen:
                        continue
                    seen.add(key)

                    discount_pct, score = base_score(price, compare)
                    images = p.get("images") or []
                    items.append({
                        "id": f"{src['store'].lower()}-{cat}-{p.get('id')}",
                        "region": "VN",
                        "store": src["store"],
                        "category": cat,
                        "condition": detect_condition(title),
                        "title": title,
                        "price": int(price),
                        "original_price": int(compare) if compare > price else 0,
                        "discount_pct": discount_pct,
                        "specs": [],
                        "value_score": score,
                        "ai_verdict": f"{discount_pct}% off at {src['store']}." if discount_pct > 0 else f"Listed at {src['store']}.",
                        "image": fix_img_url(images[0].get("src", "") if images else ""),
                        "url": build_product_url(src["base"], p, title),
                    })
            except Exception as e:
                print(f"Haravan error {url}: {e}")
                break
    return items


# ---------------- US SCRAPERS (Slickdeals RSS + eBay API) ----------------
def detect_us_store(text):
    t = text.lower()
    for name, keys in [
        ("eBay", ["ebay"]),
        ("Amazon", ["amazon"]),
        ("Newegg", ["newegg"]),
        ("BestBuy", ["best buy", "bestbuy"]),
        ("Micro Center", ["micro center", "microcenter"]),
        ("B&H Photo", ["b&h", "bhphotovideo"]),
        ("Woot", ["woot"]),
        ("Walmart", ["walmart"]),
    ]:
        if any(k in t for k in keys):
            return name
    return "Slickdeals"


def fetch_us_slickdeals():
    items = []
    seen = set()
    for feed_url, default_cat in SLICKDEALS_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=15)
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item")[:20]:
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
                if not title or not link:
                    continue

                cat = detect_category(title, default_cat)
                if not cat:
                    continue

                price_match = re.search(r"\$([\d,]+(?:\.\d{2})?)", title)
                if not price_match:
                    continue
                price = float(price_match.group(1).replace(",", ""))
                if price < 25 or price > 3500:
                    continue

                if title.lower() in seen:
                    continue
                seen.add(title.lower())

                store = detect_us_store(title + " " + desc)
                cond = detect_condition(title + " " + desc)

                items.append({
                    "id": f"us-sd-{cat}-{abs(hash(link)) % 1000000}",
                    "region": "US",
                    "store": store,
                    "category": cat,
                    "condition": cond,
                    "title": re.sub(r"\s*\$[\d,]+(?:\.\d{2})?.*$", "", title).strip() or title,
                    "price": round(price, 2),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.2,
                    "ai_verdict": f"Live US deal spotted at {store}.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"Slickdeals RSS error {feed_url}: {e}")
    return items


def fetch_ebay_api():
    cid = os.getenv("EBAY_CLIENT_ID")
    csec = os.getenv("EBAY_CLIENT_SECRET")
    if not cid or not csec:
        return []

    items = []
    try:
        tok_resp = requests.post(
            "https://api.ebay.com/identity/v1/oauth2/token",
            auth=(cid, csec),
            data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"},
            timeout=15,
        )
        token = tok_resp.json().get("access_token")
        if not token:
            return []

        queries = [
            ("EBAY_US", "US", "RTX 4070", "gpu"),
            ("EBAY_US", "US", "OLED Gaming Monitor 27", "monitor"),
            ("EBAY_US", "US", "Ryzen 7 7800X3D", "cpu"),
            ("EBAY_DE", "EU", "RTX 4070", "gpu"),
            ("EBAY_DE", "EU", "Gaming Monitor 1440p 180Hz", "monitor"),
        ]
        cond_filters = [
            ("new", "conditions:{NEW}"),
            ("refurbished", "conditions:{CERTIFIED_REFURBISHED|EXCELLENT_REFURBISHED|VERY_GOOD_REFURBISHED|SELLER_REFURBISHED}"),
            ("used", "conditions:{USED}"),
        ]

        for mkt, region, q, cat in queries:
            for cond_name, cfilter in cond_filters:
                r = requests.get(
                    "https://api.ebay.com/buy/browse/v1/item_summary/search",
                    headers={"Authorization": f"Bearer {token}", "X-EBAY-C-MARKETPLACE-ID": mkt},
                    params={"q": q, "limit": 5, "filter": f"buyingOptions:{{FIXED_PRICE}},{cfilter}"},
                    timeout=15,
                )
                if r.status_code != 200:
                    continue
                for row in r.json().get("itemSummaries", []):
                    val = float(row.get("price", {}).get("value") or 0)
                    if val <= 30:
                        continue
                    items.append({
                        "id": f"ebay-{region.lower()}-{row.get('itemId')}",
                        "region": region,
                        "store": "eBay" if region == "US" else "eBay DE",
                        "category": cat,
                        "condition": cond_name,
                        "title": row.get("title", ""),
                        "price": round(val, 2),
                        "original_price": 0,
                        "discount_pct": 0,
                        "specs": [],
                        "value_score": 8.3,
                        "ai_verdict": f"{cond_name.title()} listing on eBay.",
                        "image": fix_img_url(row.get("image", {}).get("imageUrl", "")),
                        "url": row.get("itemWebUrl", "https://www.ebay.com"),
                    })
    except Exception as e:
        print(f"eBay API error: {e}")
    return items


# ---------------- EU SCRAPERS (MyDealz RSS) ----------------
def detect_eu_store(text):
    t = text.lower()
    for name, keys in [
        ("Mindfactory", ["mindfactory"]),
        ("Caseking", ["caseking"]),
        ("Alternate", ["alternate"]),
        ("Cyberport", ["cyberport"]),
        ("Notebooksbilliger", ["notebooksbilliger", "nbb"]),
        ("MediaMarkt", ["mediamarkt", "saturn"]),
        ("eBay DE", ["ebay"]),
        ("Amazon DE", ["amazon"]),
    ]:
        if any(k in t for k in keys):
            return name
    return "MyDealz EU"


def fetch_eu_mydealz():
    items = []
    seen = set()
    for feed_url in MYDEALZ_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=15)
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item"):
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
                if not title or not link:
                    continue

                cat = detect_category(title, "auto")
                if not cat:
                    continue

                pm = re.search(r"([\d.]+(?:,\d{1,2})?)\s*€|€\s*([\d.]+(?:,\d{1,2})?)", title)
                if not pm:
                    continue
                raw_p = (pm.group(1) or pm.group(2)).replace(".", "").replace(",", ".")
                price = float(raw_p)
                if price < 25 or price > 3500:
                    continue

                if title.lower() in seen:
                    continue
                seen.add(title.lower())

                items.append({
                    "id": f"eu-md-{cat}-{abs(hash(link)) % 1000000}",
                    "region": "EU",
                    "store": detect_eu_store(title + " " + desc),
                    "category": cat,
                    "condition": detect_condition(title + " " + desc),
                    "title": title,
                    "price": round(price, 2),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.2,
                    "ai_verdict": "Live European hardware deal via MyDealz.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"MyDealz RSS error {feed_url}: {e}")
    return items


# ---------------- GEMINI AI RANKER ----------------
def rate_bucket_with_gemini(client, region, category, items):
    if not items:
        return []

    candidates = sorted(
        items,
        key=lambda x: (x["discount_pct"], x["value_score"]),
        reverse=True,
    )[:40]

    needs_ai = [d for d in candidates if not d.get("specs")]
    if client and needs_ai:
        currency = {"VN": "VND", "US": "USD", "EU": "EUR"}[region]
        payload = [
            {
                "id": d["id"],
                "store": d["store"],
                "condition": d["condition"],
                "title": d["title"],
                "price": d["price"],
                "currency": currency,
                "discount_pct": d["discount_pct"],
            }
            for d in needs_ai
        ]
        prompt = (
            f"You are a PC hardware expert evaluating {category.upper()} deals in {region} ({currency}).\n"
            "Consider product specs, New vs Refurbished vs Used condition, and price-to-performance.\n"
            "Return a JSON array for EVERY item with keys:\n"
            "- id (exact string)\n"
            "- specs (array of up to 4 short spec tags, e.g. ['27\" OLED', '240Hz', '1440p', '0.03ms'])\n"
            "- value_score (number 1.0 to 10.0; 9.0+ only for standout value)\n"
            "- ai_verdict (1 short English sentence)\n\n"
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
            for d in needs_ai:
                if d["id"] in rated_map:
                    ai = rated_map[d["id"]]
                    d["specs"] = ai.get("specs", [])[:4]
                    d["value_score"] = float(ai.get("value_score", d["value_score"]))
                    d["ai_verdict"] = ai.get("ai_verdict", d["ai_verdict"])
            print(f"Gemini rated {len(rated_map)} {region}/{category} items.")
            time.sleep(1)
        except Exception as e:
            print(f"Gemini failed for {region}/{category}: {e}")

    return sorted(candidates, key=lambda x: x["value_score"], reverse=True)[:TOP_PER_CATEGORY]


def main():
    existing_deals = []
    if DATA_PATH.exists():
        try:
            existing_deals = json.loads(DATA_PATH.read_text(encoding="utf-8")).get("deals", [])
        except Exception:
            existing_deals = []

    vn_items = fetch_vn_haravan()
    if not vn_items:
        vn_items = [d for d in existing_deals if d.get("region") == "VN"]

    ebay_items = fetch_ebay_api()
    us_live = fetch_us_slickdeals() + [d for d in ebay_items if d["region"] == "US"]
    eu_live = fetch_eu_mydealz() + [d for d in ebay_items if d["region"] == "EU"]

    us_items = us_live + [dict(d) for d in US_EU_BASELINE if d["region"] == "US"]
    eu_items = eu_live + [dict(d) for d in US_EU_BASELINE if d["region"] == "EU"]

    print(f"Collected -> VN: {len(vn_items)}, US live: {len(us_live)} (+baseline), EU live: {len(eu_live)} (+baseline)")

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None

    final_deals = []
    for region, pool in [("VN", vn_items), ("US", us_items), ("EU", eu_items)]:
        for cat in ("gpu", "monitor", "cpu", "memory"):
            cat_pool = [d for d in pool if d["category"] == cat]
            if cat_pool:
                final_deals.extend(rate_bucket_with_gemini(client, region, cat, cat_pool))

    # Automatically populate real product photos for any US/EU items missing one
    resolve_missing_images(final_deals, vn_items)

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_deals,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_deals)} total deals with images across VN, US, and EU.")


if __name__ == "__main__":
    main()
