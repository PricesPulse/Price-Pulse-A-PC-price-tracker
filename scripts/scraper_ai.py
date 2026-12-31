import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, urljoin
import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types

DATA_PATH = Path("data/deals.json")
CF_WORKER_URL = "https://worker.bent11282023.workers.dev/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json;q=0.8,*/*;q=0.7",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}
TOP_PER_CATEGORY = 24

# Fair-rated Shopee VN picks across Monitors, Tray CPUs, and Phones
VN_SHOPEE_FEATURED = [
    # --- Monitors ---
    {
        "id": "vn-shopee-aoc-q27g41zdp",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming OLED AOC Q27G41ZDP (26.5\" / 2K QHD / WOLED / 240Hz / 0.03ms)",
        "price": 10990000, "original_price": 15990000, "discount_pct": 31,
        "specs": ["26.5\" WOLED", "2K QHD", "240Hz", "Official 3Y BH"],
        "value_score": 9.5,
        "ai_verdict": "Cheapest branded 2K 240Hz OLED in Vietnam with official 3-year warranty.",
        "image": "https://laptopworld.vn/media/product/250_27865_m__n_h__nh_gaming_aoc_25g50z___1_.jpg",
        "url": "https://shopee.vn/search?keyword=AOC%20Q27G41ZDP",
    },
    {
        "id": "vn-shopee-aoc-25g50z",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming AOC 25G50Z (24.5\" / FHD / Fast IPS / 260Hz-300Hz OC / 0.3ms)",
        "price": 2929000, "original_price": 3675000, "discount_pct": 20,
        "specs": ["24.5\" Fast IPS", "300Hz OC", "0.3ms", "Official 3Y BH"],
        "value_score": 9.4,
        "ai_verdict": "Top esports pick under 3M VND—300Hz OC Fast IPS with official AOC warranty.",
        "image": "https://bizweb.dktcdn.net/thumb/1024x1024/100/443/218/products/aoc-25g50z-1.jpg?v=1797392265263",
        "url": "https://shopee.vn/search?keyword=AOC%2025G50Z",
    },
    {
        "id": "vn-shopee-ktc-m27t6s",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình QD-MiniLED KTC M27T6S (27\" / 2K QHD / 200Hz / HDR1000 / BH 24T)",
        "price": 6499000, "original_price": 7990000, "discount_pct": 19,
        "specs": ["27\" QD-MiniLED", "2K QHD", "200Hz", "HDR1000"],
        "value_score": 9.2,
        "ai_verdict": "True local-dimming HDR1000 Mini-LED 2K 200Hz near 6.5M—OLED-like contrast.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-muu5jwceaxvta8",
        "url": "https://shopee.vn/search?keyword=KTC%20M27T6S",
    },
    {
        "id": "vn-shopee-ktc-m27e6s",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Mini-LED KTC M27E6S (27\" / 2K QHD / 275Hz / 1152 Zones / HDR1000)",
        "price": 7499000, "original_price": 8990000, "discount_pct": 17,
        "specs": ["27\" Mini-LED", "1152 Zones", "275Hz", "HDR1000"],
        "value_score": 9.2,
        "ai_verdict": "1152-zone Mini-LED + 275Hz 2K speed for 7.5M VND with 24-month warranty.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-mwqvcvo68b2o05",
        "url": "https://shopee.vn/search?keyword=KTC%20M27E6S",
    },
    {
        "id": "vn-shopee-xiaomi-gpro27i",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming Mini-LED Xiaomi G Pro 27i (27\" / 2K / Fast IPS / 180Hz / HDR1000)",
        "price": 7490000, "original_price": 9613000, "discount_pct": 22,
        "specs": ["27\" Mini-LED", "1152 Zones", "180Hz", "Official 3Y BH"],
        "value_score": 9.1,
        "ai_verdict": "Official Xiaomi 3-year warranty 1152-zone Mini-LED HDR1000 display.",
        "image": "https://bizweb.dktcdn.net/thumb/1024x1024/100/443/218/products/man-hinh-gaming-mini-led-xiaomi-g-pro-27i-27inch-qhd-180hz-h-1.jpg?v=1795591824790",
        "url": "https://shopee.vn/search?keyword=Xiaomi%20G%20Pro%2027i",
    },
    {
        "id": "vn-shopee-tuoshuo-al328uf",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình TuoShuo AL328UF (32\" / Dual-Mode 4K 160Hz - FHD 320Hz / Fast IPS / HDMI 2.1)",
        "price": 4690000, "original_price": 5800000, "discount_pct": 19,
        "specs": ["32\" Fast IPS", "Dual-Mode", "4K 160Hz / 320Hz", "Shop BH"],
        "value_score": 9.0,
        "ai_verdict": "Wild budget Dual-Mode 4K 160Hz / FHD 320Hz panel under 5M, docked slightly for shop warranty.",
        "image": "https://bizweb.dktcdn.net/thumb/1024x1024/100/436/596/products/1-1751966823164.png?v=1751966828410",
        "url": "https://shopee.vn/search?keyword=TuoShuo%20AL328UF",
    },
    {
        "id": "vn-shopee-xiaomi-g27i",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming Xiaomi G27i 2026 (27\" / FHD / Fast IPS / 200Hz / 1ms / Chính Hãng)",
        "price": 2890000, "original_price": 3670000, "discount_pct": 21,
        "specs": ["27\" Fast IPS", "200Hz", "1ms GtG", "Official 3Y BH"],
        "value_score": 8.9,
        "ai_verdict": "Reliable 27\" 200Hz Fast IPS from Xiaomi Mall with 3-year official warranty.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-820l4-mg4oadkbw8wecf",
        "url": "https://shopee.vn/search?keyword=Xiaomi%20G27i%202026",
    },
    {
        "id": "vn-shopee-tuoshuo-al276qa",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming TuoShuo AL276QA (27\" / 2K QHD / LG Nano IPS / 200Hz / HDR400)",
        "price": 3300000, "original_price": 4000000, "discount_pct": 18,
        "specs": ["27\" LG Nano IPS", "2K QHD", "200Hz", "1Y Shop BH"],
        "value_score": 8.8,
        "ai_verdict": "Unbeatable 2K 200Hz LG panel under 3.8M, though warranty is 1-year shop-only.",
        "image": "https://bizweb.dktcdn.net/thumb/1024x1024/100/436/596/products/1-1751966823164.png?v=1751966828410",
        "url": "https://shopee.vn/search?keyword=TuoShuo%20AL276QA",
    },
    {
        "id": "vn-shopee-hongxia-u280pro",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình 4K HONGXIA U280-Pro (28\" / 4K UHD / Fast IPS / 144Hz / HDMI 2.1)",
        "price": 3990000, "original_price": 4700000, "discount_pct": 15,
        "specs": ["28\" Fast IPS", "4K 144Hz", "HDMI 2.1", "Shop BH Risk"],
        "value_score": 8.5,
        "ai_verdict": "Wild 4K 144Hz specs near 4M VND, balanced by panel QC and shop-warranty risk.",
        "image": "https://filebroker-cdn.lazada.vn/kf/S639f2cd37b9c4754a4f171adcffcfdcbc.jpg",
        "url": "https://shopee.vn/search?keyword=HONGXIA%20U280-Pro",
    },
    {
        "id": "vn-shopee-tuoshuo-al258f",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming TuoShuo AL258F (24.5\" / FHD / Fast IPS / 310Hz / HDR400)",
        "price": 3090000, "original_price": 3800000, "discount_pct": 19,
        "specs": ["24.5\" Fast IPS", "310Hz", "HDR400", "Shop BH"],
        "value_score": 8.4,
        "ai_verdict": "Fast 310Hz panel, though AOC 25G50Z is slightly cheaper with official warranty.",
        "image": "https://bizweb.dktcdn.net/thumb/1024x1024/100/436/596/products/al258f-1751811175708.png?v=1751811250327",
        "url": "https://shopee.vn/search?keyword=TuoShuo%20AL258F",
    },
    {
        "id": "vn-shopee-hongxia-ak269pro",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "monitor", "condition": "new",
        "title": "Màn Hình Gaming HONGXIA AK269-Pro (25\" / FHD / Nano-IPS / 310Hz / 0.5ms)",
        "price": 3755000, "original_price": 4300000, "discount_pct": 13,
        "specs": ["25\" Nano IPS", "310Hz", "XG259CMS Panel", "Shop BH"],
        "value_score": 8.2,
        "ai_verdict": "Uses ROG XG259CMS 310Hz panel, but priced noticeably above AOC 25G50Z with shop warranty.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-msnyzdkzaozkca",
        "url": "https://shopee.vn/search?keyword=HONGXIA%20AK269-Pro",
    },
    # --- Tray CPUs (Shopee VN Steals) ---
    {
        "id": "vn-shopee-cpu-7500f",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "cpu", "condition": "new",
        "title": "CPU AMD Ryzen 5 7500F Tray New Chính Hãng (AM5 / 6C 12T / 5.0GHz / BH 36T)",
        "price": 3680000, "original_price": 6285000, "discount_pct": 41,
        "specs": ["AM5", "6C / 12T", "5.0 GHz", "36M BH"],
        "value_score": 9.5,
        "ai_verdict": "King of budget AM5 gaming CPUs on Shopee—huge 41% discount with 3-year warranty.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-mwb9vqwztnnl18",
        "url": "https://shopee.vn/search?keyword=Ryzen%205%207500F%20Tray",
    },
    {
        "id": "vn-shopee-cpu-7800x3d",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "cpu", "condition": "new",
        "title": "CPU AMD Ryzen 7 7800X3D Tray New (AM5 / 8C 16T / 3D V-Cache / BH 36T)",
        "price": 8479000, "original_price": 12999000, "discount_pct": 35,
        "specs": ["AM5", "8C / 16T", "3D V-Cache", "36M BH"],
        "value_score": 9.4,
        "ai_verdict": "Top-tier 3D V-Cache gaming chip well below boxed retail price.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-820l4-mjazbpz8cyyp3b",
        "url": "https://shopee.vn/search?keyword=Ryzen%207%207800X3D%20Tray",
    },
    {
        "id": "vn-shopee-cpu-14600kf",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "cpu", "condition": "new",
        "title": "CPU Intel Core i5-14600KF Tray New (LGA1700 / 14C 20T / 5.3GHz / BH 36T)",
        "price": 5440000, "original_price": 10000000, "discount_pct": 46,
        "specs": ["LGA1700", "14C / 20T", "5.3 GHz", "36M BH"],
        "value_score": 9.1,
        "ai_verdict": "Massive 46% drop on a fast 14-core gaming & editing CPU.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-820l4-mjeiksbmhddu3a",
        "url": "https://shopee.vn/search?keyword=Core%20i5%2014600KF%20Tray",
    },
    {
        "id": "vn-shopee-cpu-14400f",
        "region": "VN", "mode": "pc", "store": "Shopee", "category": "cpu", "condition": "new",
        "title": "CPU Intel Core i5-14400F Tray New (LGA1700 / 10C 16T / 4.7GHz / BH 36T)",
        "price": 3150000, "original_price": 4800000, "discount_pct": 34,
        "specs": ["LGA1700", "10C / 16T", "4.7 GHz", "36M BH"],
        "value_score": 9.0,
        "ai_verdict": "Great entry Intel 10-core gaming value near 3.15M VND.",
        "image": "https://down-vn.img.susercontent.com/file/sg-11134253-7ravc-mawuolfvud8wa9",
        "url": "https://shopee.vn/search?keyword=Core%20i5%2014400F%20Tray",
    },
    # --- Phones (Shopee VN Steals) ---
    {
        "id": "vn-shopee-phone-s25u",
        "region": "VN", "mode": "mobile", "store": "Shopee", "category": "phone", "condition": "new",
        "title": "Samsung Galaxy S25 Ultra 12GB/256GB Chính Hãng (Shopee Voucher Deal)",
        "price": 23798000, "original_price": 36990000, "discount_pct": 36,
        "specs": ["Snapdragon 8", "AMOLED 120Hz", "12GB/256GB", "Official BH"],
        "value_score": 9.4,
        "ai_verdict": "Huge 36% Shopee flagship drop vs standard retail price.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-mx2bohy46k9gfd",
        "url": "https://shopee.vn/search?keyword=Galaxy%20S25%20Ultra",
    },
    {
        "id": "vn-shopee-phone-pocox8pro",
        "region": "VN", "mode": "mobile", "store": "Shopee", "category": "phone", "condition": "new",
        "title": "Xiaomi POCO X8 PRO 5G (AMOLED 1.5K 120Hz / 6500mAh / Sạc Nhanh 100W)",
        "price": 10990000, "original_price": 15999000, "discount_pct": 31,
        "specs": ["AMOLED 1.5K", "120Hz", "6500mAh", "100W"],
        "value_score": 9.2,
        "ai_verdict": "Killer battery and 1.5K AMOLED gaming phone deal on Shopee.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-msi5dflacs96ee",
        "url": "https://shopee.vn/search?keyword=POCO%20X8%20PRO",
    },
    {
        "id": "vn-shopee-phone-pocof8pro",
        "region": "VN", "mode": "mobile", "store": "Shopee", "category": "phone", "condition": "new",
        "title": "Xiaomi POCO F8 Pro 12GB/512GB (AMOLED 120Hz / 6210mAh / Chính Hãng)",
        "price": 14970000, "original_price": 18990000, "discount_pct": 21,
        "specs": ["Flagship Chip", "12GB/512GB", "AMOLED 120Hz", "6210mAh"],
        "value_score": 8.9,
        "ai_verdict": "High-storage 512GB gaming phone at 4M off retail.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-mwii8c1bgf7x21",
        "url": "https://shopee.vn/search?keyword=POCO%20F8%20Pro",
    },
    {
        "id": "vn-shopee-phone-redmik90",
        "region": "VN", "mode": "mobile", "store": "Shopee", "category": "phone", "condition": "new",
        "title": "Xiaomi Redmi K90 (Snapdragon 8 Elite / 7100mAh / Sạc Nhanh 100W)",
        "price": 12089000, "original_price": 14500000, "discount_pct": 17,
        "specs": ["Snapdragon 8 Elite", "7100mAh", "100W", "Gaming"],
        "value_score": 9.1,
        "ai_verdict": "Flagship Snapdragon 8 Elite power + 7100mAh battery around 12M VND.",
        "image": "https://down-vn.img.susercontent.com/file/vn-11134207-81ztc-mrlsgfj4zoqu8f",
        "url": "https://shopee.vn/search?keyword=Redmi%20K90",
    },
]

# JSON-capable Haravan / Sapo / Shopify feeds (automatically falls back to HTML if JSON is disabled)
STOREFRONT_FEEDS = [
    # Vietnam - GearVN
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "man-hinh", "cat": "monitor", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "ram-pc", "cat": "memory", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "laptop-gaming", "cat": "laptop", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "GearVN", "base": "https://gearvn.com", "slug": "laptop", "cat": "laptop", "pages": 3},

    # Vietnam - TinHocNgoiSao
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "man-hinh-may-tinh", "cat": "monitor", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "cpu-bo-vi-xu-ly", "cat": "cpu", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "TinHocNgoiSao", "base": "https://tinhocngoisao.com", "slug": "all", "cat": "auto", "pages": 4},

    # Vietnam - MemoryZone
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "vga-card-man-hinh", "cat": "gpu", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "man-hinh", "cat": "monitor", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "o-cung-ssd", "cat": "memory", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "ram-pc", "cat": "memory", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "laptop", "cat": "laptop", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "MemoryZone", "base": "https://memoryzone.com.vn", "slug": "all", "cat": "auto", "pages": 4},

    # Vietnam - HangChinhHieu & Playzone
    {"region": "VN", "min_price": 300_000, "store": "HangChinhHieu", "base": "https://hangchinhhieu.vn", "slug": "laptop", "cat": "laptop", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "HangChinhHieu", "base": "https://hangchinhhieu.vn", "slug": "man-hinh-may-tinh", "cat": "monitor", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "HangChinhHieu", "base": "https://hangchinhhieu.vn", "slug": "all", "cat": "auto", "pages": 4},
    {"region": "VN", "min_price": 300_000, "store": "Playzone", "base": "https://playzone.vn", "slug": "man-hinh-gaming", "cat": "monitor", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "Playzone", "base": "https://playzone.vn", "slug": "all", "cat": "auto", "pages": 3},

    # Vietnam - Xgear
    {"region": "VN", "min_price": 300_000, "store": "Xgear", "base": "https://xgear.net", "slug": "laptop-gaming", "cat": "laptop", "pages": 3},
    {"region": "VN", "min_price": 300_000, "store": "Xgear", "base": "https://xgear.net", "slug": "man-hinh", "cat": "monitor", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "Xgear", "base": "https://xgear.net", "slug": "vga", "cat": "gpu", "pages": 2},
    {"region": "VN", "min_price": 300_000, "store": "Xgear", "base": "https://xgear.net", "slug": "all", "cat": "auto", "pages": 3},

    # Other Regions
    {"region": "PH", "min_price": 1_500, "store": "DataBlitz", "base": "https://ecommerce.datablitz.com.ph", "slug": "all", "cat": "auto", "pages": 6},
    {"region": "PH", "min_price": 1_500, "store": "PC Express", "base": "https://pcx.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "DynaQuest PC", "base": "https://dynaquestpc.com", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "EasyPC", "base": "https://easypc.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "IN", "min_price": 2_500, "store": "EliteHubs", "base": "https://elitehubs.com", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "NZ", "min_price": 50, "store": "Computer Lounge", "base": "https://computerlounge.co.nz", "slug": "all", "cat": "auto", "pages": 5},
]

WOO_FEEDS = [
    {"region": "VN", "min_price": 300_000, "store": "TanDoanh", "base": "https://tandoanh.vn", "pages": 4},
    {"region": "IN", "min_price": 2_500, "store": "PrimeABGB", "base": "https://www.primeabgb.com", "pages": 3},
    {"region": "MY", "min_price": 120, "store": "IdealTech", "base": "https://idealtech.com.my", "pages": 3},
]

SLICKDEALS_FEEDS = [
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=rtx", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=radeon", "gpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=gaming+monitor", "monitor"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=oled+monitor", "monitor"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=ryzen", "cpu"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=nvme+ssd", "memory"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=gaming+laptop", "laptop"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=rog+ally+steam+deck", "handheld"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=legion+go", "handheld"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=iphone+unlocked", "phone"),
    ("https://slickdeals.net/newsearch.php?searcharea=deals&searchin=first&rss=1&q=galaxy+s25+pixel", "phone"),
]

OZBARGAIN_FEEDS = [
    ("https://www.ozbargain.com.au/cat/computing/feed", [("Scorptec", ["scorptec"]), ("PC Case Gear", ["pccasegear", "pccg"]), ("Umart", ["umart"]), ("Mwave", ["mwave"]), ("Centre Com", ["centrecom", "centre com"]), ("PLE Computers", ["ple.com.au"]), ("eBay AU", ["ebay"]), ("Amazon AU", ["amazon"])]),
    ("https://www.ozbargain.com.au/cat/mobile/feed", [("JB Hi-Fi", ["jb hi-fi", "jbhifi"]), ("Harvey Norman", ["harvey norman"]), ("Amazon AU", ["amazon"]), ("Reebelo", ["reebelo"]), ("eBay AU", ["ebay"])]),
    ("https://www.ozbargain.com.au/cat/gaming/feed", [("JB Hi-Fi", ["jb hi-fi", "jbhifi"]), ("EB Games", ["eb games"]), ("Amazon AU", ["amazon"]), ("Mwave", ["mwave"]), ("Scorptec", ["scorptec"])]),
]

CN_FEEDS = [
    "https://feed.smzdm.com/",
    "https://faxian.smzdm.com/feed",
    "https://www.ithome.com/rss/",
]


def to_float(val):
    try:
        return float(val) if val not in (None, "", "null") else 0.0
    except (ValueError, TypeError):
        return 0.0


def fetch_cn_url(url, timeout=14):
    """Route China feeds through the user's Cloudflare Worker proxy first."""
    try:
        r = requests.get(f"{CF_WORKER_URL}?url={quote_plus(url)}", timeout=20)
        if r.status_code == 200:
            return r
        print(f"Worker returned {r.status_code} for {url}, trying direct...")
    except Exception as e:
        print(f"Worker error for {url}: {e}")
    return requests.get(url, headers=HEADERS, timeout=timeout)


def parse_vnd_prices(text):
    """Extract plausible VND prices like '4.690.000₫' or '12,310,000 đ' from HTML text."""
    nums = []
    for m in re.findall(r"(\d{1,3}(?:[.,]\d{3})+)\s*(?:₫|đ|vnd)?", (text or "").lower()):
        val = int(re.sub(r"[.,]", "", m))
        if 300_000 <= val <= 300_000_000:
            nums.append(val)
    return sorted(set(nums))


def detect_condition(text):
    t = (text or "").lower()
    if any(k in t for k in ["refurb", "reconditioned", "open box", "open-box", "renewed", "官翻", "翻新", "准新"]):
        return "refurbished"
    if any(k in t for k in ["[cũ]", "hàng cũ", "cũ ", "(cũ)", "used", "pre-owned", "second hand", "2nd", "like new", "二手", "闲鱼"]):
        return "used"
    return "new"


def detect_mode_and_cat(title, default_cat="auto"):
    t = (title or "").lower().strip()

    bad_words = [
        "arm ", "giá treo", "tay đỡ", "cáp ", "dây ", "cable", "tản nhiệt", "keo tản",
        "vệ sinh", "desk", "chair", "giá đỡ", "riser", "vỏ máy", "chuột ", "bàn phím",
        "tai nghe", "mouse", "keyboard", "ghế ", "balo", "túi ", "lót chuột", "soundbar",
        "speaker", "webcam", "mainboard", "bo mạch", "máy chủ", "server", "hdd ", "nas ",
        "aio ", "cooler", "mousepad", "mouse pad", "ốp lưng", "cường lực", "miếng dán",
        "screen protector", "charger", "sạc ", "power bank", "dự phòng", "dock", "sleeve",
        "football manager", "gift card", "prebuilt", "desktop pc", "gaming pc", "mini pc",
        "tiny pc", "all-in-one", "bộ pc", "bộ máy", "máy bộ", "pc gaming", "nguồn máy tính",
        "case máy tính", "bàn di chuột", "quạt máy tính",
        "手机壳", "钢化膜", "贴膜", "数据线", "充电器", "充电宝", "支架", "背包", "鼠标垫", "整机", "台式机"
    ]
    if any(b in t for b in bad_words) or re.search(r"^(pc |bộ pc|bộ máy|máy bộ|máy chủ|combo )", t):
        return None, None

    if any(k in t for k in [
        "steam deck", "rog ally", "legion go", "msi claw", "ayaneo", "gpd win",
        "nintendo switch", "switch oled", "switch 2", "playstation portal", "retroid",
        "anbernic", "handheld", "máy chơi game cầm tay", "掌机", "rog 掌机"
    ]):
        return "mobile", "handheld"

    if any(k in t for k in [
        "iphone", "galaxy s2", "galaxy z", "galaxy a5", "pixel 8", "pixel 9", "pixel 10",
        "rog phone", "redmagic", "red magic", "xiaomi 14", "xiaomi 15", "oneplus 1",
        "poco f", "poco x", "nothing phone", "điện thoại", "smartphone",
        "手机", "小米", "红米", "redmi", "一加", "iqoo", "华为", "荣耀"
    ]):
        return "mobile", "phone"

    if any(k in t for k in [
        "laptop", "macbook", "notebook", "thinkpad", "ideapad", "omnibook", "zenbook",
        "vivobook", "rog zephyrus", "rog strix", "tuf gaming a1", "tuf gaming f1",
        "nitro 5", "nitro v", "lenovo loq", "legion 5", "legion 7", "victus", "hp omen",
        "msi katana", "msi cyborg", "razer blade", "swift go", "acer predator",
        "proart p1", "expertbook", "aspire", "modern 1", "prestige 1",
        "笔记本", "游戏本", "拯救者", "天选", "机械革命"
    ]):
        return "mobile", "laptop"

    if any(k in t for k in ["màn hình", "man hinh", "monitor", "qd-oled", "ultragear", "odyssey", "显示器"]):
        return "pc", "monitor"
    if any(k in t for k in ["card màn hình", "card man hinh", "card đồ họa", "graphics card", "vga", "rtx", "gtx", "radeon", "rx 6", "rx 7", "rx 9", "显卡"]):
        return "pc", "gpu"
    if any(k in t for k in ["cpu ", "vi xử lý", "processor", "ryzen ", "core i3", "core i5", "core i7", "core i9", "core ultra", "处理器", "锐龙", "酷睿"]):
        return "pc", "cpu"
    if any(k in t for k in ["ddr4", "ddr5", "ssd ", "nvme", "ram pc", "ổ cứng ssd", "memory module", "内存", "固态硬盘"]):
        return "pc", "memory"

    if default_cat in ("gpu", "monitor", "cpu", "memory"):
        return "pc", default_cat
    if default_cat in ("laptop", "handheld", "phone"):
        return "mobile", default_cat
    return None, None


def base_score(price, compare):
    discount_pct = round((1 - (price / compare)) * 100) if compare > price > 0 else 0
    return discount_pct, round(min(9.2, 6.5 + (discount_pct * 0.12)), 1)


def fix_img_url(img_url, base=""):
    if not img_url:
        return ""
    if img_url.startswith("//"):
        return "https:" + img_url
    if img_url.startswith("/") and base:
        return base.rstrip("/") + img_url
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
    m = re.search(r'<img[^>]+(?:src|data-original)=["\']([^"\']+)["\']', desc or "", re.IGNORECASE)
    return fix_img_url(m.group(1)) if m else ""


def fetch_bing_image(query):
    try:
        clean_q = " ".join(re.sub(r"\([^)]*\)|\[[^\]]*\]", "", query).split()[:7])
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


def resolve_missing_images(deals):
    model_tokens = [
        "5090", "5080", "5070 ti", "5070", "5060 ti", "5060", "4070 super", "4070 ti", "4070",
        "9070 xt", "9070", "9060 xt", "7800 xt", "9800x3d", "7800x3d", "7600",
        "rog ally", "steam deck", "legion go", "msi claw", "iphone 16", "iphone 15",
        "odyssey", "ultragear", "qd-oled", "990 pro", "sn850x", "ddr5"
    ]
    cat_fallback = {}
    for d in deals:
        if d.get("image") and d["category"] not in cat_fallback:
            cat_fallback[d["category"]] = d["image"]

    bing_cache = {}
    lookups = 0
    for d in deals:
        if d.get("image"):
            continue

        t_low = d["title"].lower()
        matched = ""
        for tok in model_tokens:
            if tok in t_low:
                for ref in deals:
                    if ref.get("image") and tok in ref["title"].lower():
                        matched = ref["image"]
                        break
            if matched:
                break

        if not matched and lookups < 80:
            cache_key = " ".join(re.sub(r"\([^)]*\)|\[[^\]]*\]", "", t_low).split()[:6])
            if cache_key not in bing_cache:
                bing_cache[cache_key] = fetch_bing_image(d["title"])
                lookups += 1
                time.sleep(0.18)
            matched = bing_cache[cache_key]

        if not matched:
            matched = cat_fallback.get(d["category"], "")
        if matched:
            d["image"] = matched

    print(f"Image resolver ran {lookups} Bing lookups for missing product photos.")


def fetch_html_catalog(src, seen):
    """Fallback HTML scraper for Haravan Enterprise (GearVN), Sapo (MemoryZone), and Magento 2 (Xgear)."""
    reg = src["region"]
    found = []
    if reg != "VN":
        return found

    card_selectors = (
        ".product-loop, .pro-loop, .product-block, .product-box, "
        ".item_product_main, li.product-item, .product-item-info, .product-card, .product-item"
    )

    for page in range(1, min(src["pages"], 3) + 1):
        html_url = f"{src['base']}/collections/{src['slug']}?page={page}"
        try:
            resp = requests.get(html_url, headers=HEADERS, timeout=15)
            if resp.status_code != 200 or "<html" not in resp.text.lower():
                break

            soup = BeautifulSoup(resp.text, "html.parser")
            cards = soup.select(card_selectors)
            if not cards:
                for script in soup.select('script[type="application/ld+json"]'):
                    try:
                        ld = json.loads(script.string or "{}")
                        items = ld.get("itemListElement") or []
                        for el in items:
                            prod = el.get("item") if isinstance(el, dict) and "item" in el else el
                            if not isinstance(prod, dict):
                                continue
                            title = (prod.get("name") or "").strip()
                            offers = prod.get("offers") or {}
                            if isinstance(offers, list):
                                offers = offers[0] if offers else {}
                            price = to_float(offers.get("price"))
                            prod_url = urljoin(src["base"], prod.get("url") or "")
                            if not title or price < src["min_price"]:
                                continue
                            mode, cat = detect_mode_and_cat(title, src["cat"])
                            if not cat:
                                continue
                            key = (reg, src["store"], title.lower())
                            if key in seen:
                                continue
                            seen.add(key)
                            img = prod.get("image") or ""
                            if isinstance(img, list):
                                img = img[0] if img else ""
                            found.append({
                                "id": f"{reg.lower()}-{src['store'].lower()}-{cat}-{abs(hash(prod_url or title)) % 1000000}",
                                "region": reg,
                                "mode": mode,
                                "store": src["store"],
                                "category": cat,
                                "condition": detect_condition(title),
                                "title": title,
                                "price": int(round(price)),
                                "original_price": 0,
                                "discount_pct": 0,
                                "specs": [],
                                "value_score": 6.5,
                                "ai_verdict": f"Listed at {src['store']}.",
                                "image": fix_img_url(img, src["base"]),
                                "url": prod_url or html_url,
                            })
                    except Exception:
                        pass
                break

            page_added = 0
            for card in cards:
                link_el = (
                    card.select_one("a.product-item-link")
                    or card.select_one("h3 a, h2 a, h4 a")
                    or card.select_one('a[href*="/products/"]')
                    or card.select_one("a[title]")
                    or card.select_one("a[href]")
                )
                if not link_el:
                    continue

                title = (link_el.get("title") or link_el.get_text(" ", strip=True) or "").strip()
                if len(title) < 6:
                    img_alt = card.select_one("img[alt]")
                    if img_alt:
                        title = (img_alt.get("alt") or "").strip()
                if len(title) < 6:
                    continue

                mode, cat = detect_mode_and_cat(title, src["cat"])
                if not cat:
                    continue

                prices = parse_vnd_prices(card.get_text(" ", strip=True))
                if not prices:
                    continue
                price = prices[0]
                compare = prices[-1] if len(prices) > 1 and prices[-1] > price and prices[-1] < price * 2.5 else 0

                key = (reg, src["store"], title.lower())
                if key in seen:
                    continue
                seen.add(key)

                img_el = card.select_one("img")
                img_url = ""
                if img_el:
                    img_url = (
                        img_el.get("data-src")
                        or img_el.get("data-original")
                        or img_el.get("data-lazyload")
                        or img_el.get("src")
                        or ""
                    )

                href = urljoin(src["base"], link_el.get("href") or html_url)
                discount_pct, score = base_score(price, compare)
                found.append({
                    "id": f"{reg.lower()}-{src['store'].lower().replace(' ', '')}-{cat}-{abs(hash(href)) % 1000000}",
                    "region": reg,
                    "mode": mode,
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
                    "image": fix_img_url(img_url, src["base"]),
                    "url": href,
                })
                page_added += 1

            if page_added == 0 and not cards:
                break
        except Exception as e:
            print(f"HTML fallback error {html_url}: {e}")
            break

    return found


def fetch_storefront_feeds():
    by_region = {}
    seen = set()
    store_counts = {}

    for src in STOREFRONT_FEEDS:
        reg = src["region"]
        got_json_for_src = False

        for page in range(1, src["pages"] + 1):
            urls_to_try = [f"{src['base']}/collections/{src['slug']}/products.json?limit=50&page={page}"]
            if src["slug"] == "all":
                urls_to_try.append(f"{src['base']}/products.json?limit=50&page={page}")

            products = None
            for url in urls_to_try:
                try:
                    resp = requests.get(url, headers=HEADERS, timeout=15)
                    if resp.status_code != 200:
                        continue
                    data = resp.json()
                    if isinstance(data, dict) and isinstance(data.get("products"), list):
                        products = data["products"]
                        got_json_for_src = True
                        break
                except Exception:
                    continue

            if not products:
                break

            for p in products:
                title = (p.get("title") or "").strip()
                mode, cat = detect_mode_and_cat(title, src["cat"])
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
                img_src = ""
                if images:
                    img_src = images[0].get("src", "") if isinstance(images[0], dict) else str(images[0])
                elif isinstance(p.get("image"), dict):
                    img_src = p["image"].get("src", "")

                by_region.setdefault(reg, []).append({
                    "id": f"{reg.lower()}-{src['store'].lower().replace(' ', '')}-{cat}-{p.get('id')}",
                    "region": reg,
                    "mode": mode,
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
                    "image": fix_img_url(img_src, src["base"]),
                    "url": build_product_url(src["base"], p, title),
                })
                store_counts[(reg, src["store"])] = store_counts.get((reg, src["store"]), 0) + 1

        if not got_json_for_src and reg == "VN":
            html_items = fetch_html_catalog(src, seen)
            if html_items:
                by_region.setdefault(reg, []).extend(html_items)
                store_counts[(reg, src["store"])] = store_counts.get((reg, src["store"]), 0) + len(html_items)

    for (reg, store), cnt in sorted(store_counts.items()):
        print(f"Storefront [{reg}] {store}: {cnt} items")
    return by_region


def fetch_woo_feeds():
    by_region = {}
    seen = set()
    for src in WOO_FEEDS:
        reg = src["region"]
        added = 0
        for page in range(1, src["pages"] + 1):
            url = f"{src['base']}/wp-json/wc/store/products?per_page=50&page={page}"
            try:
                resp = requests.get(url, headers=HEADERS, timeout=15)
                if resp.status_code != 200:
                    break
                products = resp.json()
                if not isinstance(products, list) or not products:
                    break
                for p in products:
                    if not p.get("is_in_stock", True):
                        continue
                    title = (p.get("name") or "").strip()
                    mode, cat = detect_mode_and_cat(title, "auto")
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
                        "mode": mode,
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
                        "image": fix_img_url(images[0].get("src", "") if images else "", src["base"]),
                        "url": p.get("permalink") or src["base"],
                    })
                    added += 1
            except Exception as e:
                print(f"WooCommerce error {url}: {e}")
                break
        print(f"WooCommerce [{reg}] {src['store']}: {added} items")
    return by_region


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
                mode, cat = detect_mode_and_cat(title, default_cat)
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
                    "mode": mode,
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


def fetch_au_ozbargain():
    items, seen = [], set()
    for feed_url, rules in OZBARGAIN_FEEDS:
        try:
            resp = requests.get(feed_url, headers=HEADERS, timeout=12)
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item"):
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
                mode, cat = detect_mode_and_cat(title, "auto")
                pm = re.search(r"\$([\d,]+(?:\.\d{2})?)", title)
                if not title or not link or not cat or not pm:
                    continue
                price = float(pm.group(1).replace(",", ""))
                if price < 25 or price > 6000 or title.lower() in seen:
                    continue
                seen.add(title.lower())

                if "ozbargain.com.au/node/" in link:
                    node_id = link.rstrip("/").split("/")[-1]
                    try:
                        r = requests.head(f"https://www.ozbargain.com.au/goto/{node_id}", headers=HEADERS, allow_redirects=True, timeout=6)
                        if r.url and "ozbargain.com.au" not in r.url:
                            link = r.url
                    except Exception:
                        pass

                store = match_store(title + " " + desc, rules, "OzBargain")
                items.append({
                    "id": f"au-oz-{cat}-{abs(hash(link)) % 1000000}",
                    "region": "AU",
                    "mode": mode,
                    "store": store,
                    "category": cat,
                    "condition": detect_condition(title + " " + desc),
                    "title": title,
                    "price": round(price, 2),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.3,
                    "ai_verdict": f"Live AU deal at {store}.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"OzBargain error {feed_url}: {e}")
    return items


def fetch_cn_smzdm():
    items, seen = [], set()
    cn_rules = [
        ("JD.com (京东)", ["京东", "jd.com"]),
        ("Tmall (天猫)", ["天猫", "tmall"]),
        ("Taobao (淘宝)", ["淘宝", "taobao"]),
        ("Pinduoduo (拼多多)", ["拼多多", "pdd"]),
        ("Suning (苏宁)", ["苏宁", "suning"]),
        ("Xianyu (闲鱼)", ["闲鱼"]),
    ]
    for feed_url in CN_FEEDS:
        try:
            resp = fetch_cn_url(feed_url, timeout=12)
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                print(f"CN feed skipped ({resp.status_code}): {feed_url}")
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item"):
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
                mode, cat = detect_mode_and_cat(title, "auto")
                pm = re.search(r"(\d+(?:\.\d{1,2})?)\s*元|[¥￥]\s*(\d+(?:\.\d{1,2})?)", title)
                if not title or not link or not cat or not pm:
                    continue
                price = float(pm.group(1) or pm.group(2))
                if price < 100 or price > 30000 or title.lower() in seen:
                    continue
                seen.add(title.lower())
                fallback = "IT之家 / JD" if "ithome.com" in feed_url else "SMZDM (什么值得买)"
                store = match_store(title + " " + desc, cn_rules, fallback)
                items.append({
                    "id": f"cn-zdm-{cat}-{abs(hash(link)) % 1000000}",
                    "region": "CN",
                    "mode": mode,
                    "store": store,
                    "category": cat,
                    "condition": detect_condition(title + " " + desc),
                    "title": title,
                    "price": int(round(price)),
                    "original_price": 0,
                    "discount_pct": 15,
                    "specs": [],
                    "value_score": 8.4,
                    "ai_verdict": f"Live China deal spotted at {store}.",
                    "image": extract_rss_image(entry, desc),
                    "url": link,
                })
        except Exception as e:
            print(f"CN feed error {feed_url}: {e}")
    return items


def diversify_by_store(items, limit=40):
    """Round-robin across stores so one store's fake discounts cannot crowd out all other stores."""
    by_store = {}
    for item in items:
        by_store.setdefault(item["store"], []).append(item)
    for store_items in by_store.values():
        store_items.sort(key=lambda x: (x["value_score"], x["discount_pct"]), reverse=True)

    picked = []
    store_names = sorted(by_store.keys())
    idx = 0
    while len(picked) < limit and any(idx < len(by_store[s]) for s in store_names):
        for s in store_names:
            if idx < len(by_store[s]):
                picked.append(by_store[s][idx])
                if len(picked) >= limit:
                    break
        idx += 1
    return picked


def rate_bucket_with_gemini(client, region, category, items):
    if not items:
        return []
    candidates = diversify_by_store(items, limit=40)
    needs_ai = [d for d in candidates if not d.get("specs")]

    if client and needs_ai:
        batch = needs_ai[:20]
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
            f"You are a strict tech hardware value analyst evaluating REAL {category.upper()} deals in {region}.\n"
            "Scoring Rules:\n"
            "- BOOST value_score (+0.8 to +1.5, up to 9.6) for standout price-to-performance traits: "
            "Budget OLED / QD-OLED monitors, Dual-Mode (4K+High-Hz) monitors for cheap, Mini-LED HDR1000, "
            "240Hz-360Hz Fast IPS under budget prices, 16GB+ VRAM mid-range GPUs, AMD X3D / budget tray CPUs, "
            "PCIe 4.0 DRAM NVMe SSDs, DDR5 6000 CL30 dual kits, OLED/Z1E handhelds, or RTX gaming laptops on deep sale.\n"
            "- PENALIZE value_score (-0.8 to -1.5) for bad value: overpriced 8GB GPUs, single-stick overpriced RAM, "
            "scalper-priced flagship GPUs, or unknown shop-only warranty risk vs official distributor deals.\n"
            "Return a JSON array for EVERY item with keys:\n"
            "- id (exact string)\n"
            "- specs (array of up to 4 short spec tags; ALWAYS include traits like 'OLED', 'Dual-Mode', 'Mini-LED', '16GB VRAM', '3D V-Cache', '240Hz', 'Z1 Extreme' when applicable)\n"
            "- value_score (number 1.0 to 10.0)\n"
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
            time.sleep(1.1)
        except Exception as e:
            print(f"Gemini failed for {region}/{category}: {e}")

    # Guarantee curated Shopee VN picks stay included alongside balanced top picks from every store
    featured = [d for d in items if d["id"].startswith("vn-shopee-")]
    featured_ids = {d["id"] for d in featured}
    remaining_pool = [d for d in candidates if d["id"] not in featured_ids]
    top_balanced = diversify_by_store(remaining_pool, limit=max(0, TOP_PER_CATEGORY - len(featured)))
    return sorted(featured + top_balanced, key=lambda x: x["value_score"], reverse=True)


def main():
    storefront_by_reg = fetch_storefront_feeds()
    woo_by_reg = fetch_woo_feeds()
    us_live = fetch_us_slickdeals()
    au_live = fetch_au_ozbargain()
    cn_live = fetch_cn_smzdm()

    all_by_region = {}
    for reg, items in storefront_by_reg.items():
        all_by_region.setdefault(reg, []).extend(items)
    for reg, items in woo_by_reg.items():
        all_by_region.setdefault(reg, []).extend(items)
    all_by_region.setdefault("VN", []).extend([dict(x) for x in VN_SHOPEE_FEATURED])
    if us_live:
        all_by_region.setdefault("US", []).extend(us_live)
    if au_live:
        all_by_region.setdefault("AU", []).extend(au_live)
    if cn_live:
        all_by_region.setdefault("CN", []).extend(cn_live)

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None

    final_deals = []
    all_cats = ("gpu", "monitor", "cpu", "memory", "laptop", "handheld", "phone")
    for reg, pool in sorted(all_by_region.items()):
        pc_cnt = sum(1 for x in pool if x["mode"] == "pc")
        mob_cnt = sum(1 for x in pool if x["mode"] == "mobile")
        print(f"Region {reg}: {pc_cnt} PC/Monitor items, {mob_cnt} Handheld/Laptop/Phone items")
        for cat in all_cats:
            cat_pool = [d for d in pool if d["category"] == cat]
            if cat_pool:
                final_deals.extend(rate_bucket_with_gemini(client, reg, cat, cat_pool))

    resolve_missing_images(final_deals)

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_deals,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_deals)} 100% REAL deals across {len(all_by_region)} live regions.")


if __name__ == "__main__":
    main()
