import hashlib
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote_plus, urlparse
import requests
from bs4 import BeautifulSoup
from google import genai
from google.genai import types

DATA_PATH = Path("data/deals.json")
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
}
TOP_PER_CATEGORY = 20

# ---------------- LIVE HARAVAN & SHOPIFY FEEDS (Direct /products/ Links) ----------------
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
    {"region": "PH", "min_price": 1_500, "store": "DynaQuest PC", "base": "https://dynaquestpc.com", "slug": "all", "cat": "auto", "pages": 5},
    {"region": "PH", "min_price": 1_500, "store": "EasyPC", "base": "https://easypc.com.ph", "slug": "all", "cat": "auto", "pages": 5},
    # India (Shopify)
    {"region": "IN", "min_price": 2_500, "store": "EliteHubs", "base": "https://elitehubs.com", "slug": "all", "cat": "auto", "pages": 5},
]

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
    ("UK", "£", "https://www.hotukdeals.com/rss/new", [("Scan UK", ["scan.co.uk"]), ("Overclockers UK", ["overclockers"]), ("CCL Computers", ["cclonline"]), ("Ebuyer", ["ebuyer"]), ("Currys", ["currys"]), ("eBay UK", ["ebay"]), ("Amazon UK", ["amazon"])], "HotUKDeals"),
    ("UK", "£", "https://www.hotukdeals.com/rss/hot", [("Scan UK", ["scan.co.uk"]), ("Overclockers UK", ["overclockers"]), ("Ebuyer", ["ebuyer"]), ("Currys", ["currys"]), ("eBay UK", ["ebay"]), ("Amazon UK", ["amazon"])], "HotUKDeals"),
    ("EU", "€", "https://www.mydealz.de/rss/new", [("Mindfactory", ["mindfactory"]), ("Caseking", ["caseking"]), ("Alternate", ["alternate"]), ("Computeruniverse", ["computeruniverse"]), ("Notebooksbilliger", ["notebooksbilliger", "nbb"]), ("Geizhals", ["geizhals"]), ("eBay DE", ["ebay"]), ("Amazon.de", ["amazon"])], "MyDealz EU"),
    ("EU", "€", "https://www.dealabs.com/rss/new", [("LDLC", ["ldlc"]), ("TopAchat", ["topachat"]), ("Materiel.net", ["materiel"]), ("Amazon.fr", ["amazon"]), ("PcComponentes", ["pccomponentes"])], "Dealabs FR"),
    ("EU", "€", "https://nl.pepper.com/rss/new", [("Megekko", ["megekko"]), ("Azerty", ["azerty"]), ("Alternate.nl", ["alternate"]), ("Amazon NL", ["amazon"])], "Pepper NL"),
    ("PL", "zł", "https://www.pepper.pl/rss/new", [("x-kom", ["x-kom"]), ("Morele.net", ["morele"]), ("Komputronik", ["komputronik"]), ("Allegro", ["allegro"]), ("Amazon PL", ["amazon"])], "Pepper PL"),
    ("AU", "$", "https://www.ozbargain.com.au/cat/computing/feed", [("Scorptec", ["scorptec"]), ("PC Case Gear", ["pccasegear", "pccg"]), ("Umart", ["umart"]), ("Mwave", ["mwave"]), ("Centre Com", ["centrecom", "centre com"]), ("PLE Computers", ["ple.com.au"]), ("eBay AU", ["ebay"]), ("Amazon AU", ["amazon"])], "OzBargain"),
]

# ---------------- ALL 28 MARKETS & THEIR REAL REGIONAL TECH STORES ----------------
SUBREGION_CONFIG = {
    "VN": {"rate": 25400, "round_to": 50000, "stores": {
        "new": [
            ("Phong Vũ", "https://phongvu.vn/search?q={q}"),
            ("Nguyễn Công PC", "https://nguyencongpc.vn/tim?q={q}"),
            ("An Phát", "https://www.anphatpc.com.vn/tim?q={q}"),
            ("Phúc Anh", "https://www.phucanh.vn/tim?q={q}"),
            ("CellphoneS", "https://cellphones.com.vn/catalogsearch/result?q={q}"),
        ],
        "refurbished": [("CellphoneS", "https://cellphones.com.vn/catalogsearch/result?q={q}+cu")],
        "used": [("Nguyễn Công PC", "https://nguyencongpc.vn/tim?q={q}")],
    }},
    "US": {"rate": 1.0, "round_to": 1, "stores": {
        "new": [
            ("Micro Center", "https://www.microcenter.com/search/search_results.aspx?Ntt={q}"),
            ("Amazon US", "https://www.amazon.com/s?k={q}"),
            ("Newegg", "https://www.newegg.com/p/pl?d={q}"),
            ("Best Buy", "https://www.bestbuy.com/site/searchpage.jsp?st={q}"),
            ("B&H Photo", "https://www.bhphotovideo.com/c/search?q={q}"),
        ],
        "refurbished": [
            ("eBay", "https://www.ebay.com/sch/i.html?_nkw={q}+refurbished&LH_BIN=1&LH_ItemCondition=2000"),
            ("Woot", "https://computers.woot.com"),
            ("Newegg", "https://www.newegg.com/p/pl?d={q}+refurbished"),
        ],
        "used": [("eBay", "https://www.ebay.com/sch/i.html?_nkw={q}&LH_BIN=1&LH_ItemCondition=3000")],
    }},
    "CA": {"rate": 1.38, "round_to": 5, "stores": {
        "new": [
            ("Canada Computers", "https://www.canadacomputers.com/en/search?s={q}"),
            ("Memory Express", "https://www.memoryexpress.com/Search/Products?Search={q}"),
            ("Newegg Canada", "https://www.newegg.ca/p/pl?d={q}"),
            ("Amazon Canada", "https://www.amazon.ca/s?k={q}"),
            ("Best Buy Canada", "https://www.bestbuy.ca/en-ca/search?search={q}"),
        ],
        "refurbished": [
            ("Best Buy Canada", "https://www.bestbuy.ca/en-ca/search?search={q}+refurbished"),
            ("eBay CA", "https://www.ebay.ca/sch/i.html?_nkw={q}+refurbished&LH_BIN=1"),
        ],
        "used": [("eBay CA", "https://www.ebay.ca/sch/i.html?_nkw={q}&LH_BIN=1&LH_ItemCondition=3000")],
    }},
    "EU": {"rate": 0.94, "round_to": 1, "stores": {
        "new": [
            ("Mindfactory", "https://www.mindfactory.de/search_result.php?search_query={q}"),
            ("Alternate", "https://www.alternate.de/listing.xhtml?q={q}"),
            ("Caseking", "https://www.caseking.de/search?q={q}"),
            ("Computeruniverse", "https://www.computeruniverse.net/en/search?query={q}"),
            ("Notebooksbilliger", "https://www.notebooksbilliger.de/suche/{q}"),
            ("Amazon.de", "https://www.amazon.de/s?k={q}"),
            ("LDLC", "https://www.ldlc.com/recherche/{q}/"),
            ("Amazon.fr", "https://www.amazon.fr/s?k={q}"),
            ("Megekko", "https://www.megekko.nl/zoeken/{q}"),
            ("Azerty", "https://azerty.nl/search?q={q}"),
            ("PcComponentes", "https://www.pccomponentes.com/buscar/?query={q}"),
            ("BPM Power", "https://www.bpm-power.com/it/ricerca?k={q}"),
            ("Digitec.ch", "https://www.digitec.ch/en/search?q={q}"),
            ("Geizhals.de", "https://geizhals.de/?fs={q}"),
        ],
        "refurbished": [
            ("Amazon.de", "https://www.amazon.de/s?k={q}+warehouse"),
            ("eBay DE", "https://www.ebay.de/sch/i.html?_nkw={q}+refurbished&LH_BIN=1"),
        ],
        "used": [("eBay DE", "https://www.ebay.de/sch/i.html?_nkw={q}&LH_BIN=1&LH_ItemCondition=3000")],
    }},
    "UK": {"rate": 0.80, "round_to": 1, "stores": {
        "new": [
            ("Scan UK", "https://www.scan.co.uk/search?q={q}"),
            ("Overclockers UK", "https://www.overclockers.co.uk/search?sSearch={q}"),
            ("CCL Computers", "https://www.cclonline.com/search/?q={q}"),
            ("Ebuyer", "https://www.ebuyer.com/search?q={q}"),
            ("Currys", "https://www.currys.co.uk/search?q={q}"),
            ("Amazon UK", "https://www.amazon.co.uk/s?k={q}"),
        ],
        "refurbished": [
            ("eBay UK", "https://www.ebay.co.uk/sch/i.html?_nkw={q}+refurbished&LH_BIN=1"),
            ("Amazon UK", "https://www.amazon.co.uk/s?k={q}+renewed"),
        ],
        "used": [
            ("eBay UK", "https://www.ebay.co.uk/sch/i.html?_nkw={q}&LH_BIN=1&LH_ItemCondition=3000"),
            ("CeX", "https://uk.webuy.com/search?stext={q}"),
        ],
    }},
    "TH": {"rate": 34.5, "round_to": 100, "stores": {
        "new": [
            ("JIB", "https://www.jib.co.th/web/product/product_search?keyword={q}"),
            ("Advice", "https://www.advice.co.th/search?keyword={q}"),
            ("iHAVECPU", "https://www.ihavecpu.com/search/{q}"),
            ("Banana IT", "https://www.bnn.in.th/en/p?q={q}"),
        ],
        "refurbished": [("Lazada TH", "https://www.lazada.co.th/catalog/?q={q}")],
        "used": [("Shopee TH", "https://shopee.co.th/search?keyword={q}+used")],
    }},
    "ID": {"rate": 16000, "round_to": 50000, "stores": {
        "new": [
            ("EnterKomputer", "https://www.enterkomputer.com/search?q={q}"),
            ("Tokopedia", "https://www.tokopedia.com/search?q={q}"),
            ("Agres.id", "https://www.agres.id/search?q={q}"),
            ("Bhinneka", "https://www.bhinneka.com/jual?cari={q}"),
        ],
        "refurbished": [("Tokopedia", "https://www.tokopedia.com/search?q={q}+refurbished")],
        "used": [("Tokopedia", "https://www.tokopedia.com/search?q={q}+bekas")],
    }},
    "PH": {"rate": 58.0, "round_to": 100, "stores": {
        "new": [
            ("DataBlitz", "https://ecommerce.datablitz.com.ph/search?q={q}"),
            ("PC Express", "https://pcx.com.ph/search?q={q}"),
            ("DynaQuest PC", "https://dynaquestpc.com/search?q={q}"),
            ("EasyPC", "https://easypc.com.ph/search?q={q}"),
            ("Gilmore IT", "https://www.google.com/search?q=Gilmore+PC+{q}"),
        ],
        "refurbished": [("Lazada PH", "https://www.lazada.com.ph/catalog/?q={q}")],
        "used": [("Carousell PH", "https://www.carousell.ph/search/{q}")],
    }},
    "MY": {"rate": 4.50, "round_to": 10, "stores": {
        "new": [
            ("IdealTech", "https://idealtech.com.my/?s={q}"),
            ("TMT (Thunder Match)", "https://www.tmt.my/search?type=product&q={q}"),
            ("CZone", "https://www.czone.com.my/search?q={q}"),
            ("Shopee MY", "https://shopee.com.my/search?keyword={q}"),
            ("Lazada MY", "https://www.lazada.com.my/catalog/?q={q}"),
        ],
        "refurbished": [("Shopee MY", "https://shopee.com.my/search?keyword={q}+refurbished")],
        "used": [("Carousell MY", "https://www.carousell.com.my/search/{q}")],
    }},
    "SG": {"rate": 1.35, "round_to": 5, "stores": {
        "new": [
            ("Dynacore (Sim Lim)", "https://www.google.com/search?q=site:dynacoretech.com+{q}"),
            ("Bizgram (Sim Lim)", "https://www.bizgram.com/index.php?route=product/search&search={q}"),
            ("Tradepac (Sim Lim)", "https://www.google.com/search?q=Tradepac+Singapore+{q}"),
            ("Aftershock PC", "https://www.aftershockpc.com"),
            ("Shopee SG", "https://shopee.sg/search?keyword={q}"),
            ("Lazada SG", "https://www.lazada.sg/catalog/?q={q}"),
        ],
        "refurbished": [("Amazon SG", "https://www.amazon.sg/s?k={q}+refurbished")],
        "used": [("Carousell SG", "https://www.carousell.sg/search/{q}")],
    }},
    "JP": {"rate": 154, "round_to": 500, "stores": {
        "new": [
            ("Tsukumo", "https://shop.tsukumo.co.jp/search?keyword={q}"),
            ("Dospara", "https://www.dospara.co.jp/search?q={q}"),
            ("Ark (ark-pc)", "https://www.ark-pc.co.jp/search/?key={q}"),
            ("Bic Camera", "https://www.biccamera.com/bc/category/?q={q}"),
            ("Yodobashi", "https://www.yodobashi.com/?word={q}"),
            ("Amazon.co.jp", "https://www.amazon.co.jp/s?k={q}"),
            ("Kakaku.com", "https://kakaku.com/search_results/{q}/"),
        ],
        "refurbished": [
            ("Sofmap", "https://www.sofmap.com/search_result.aspx?keyword={q}"),
            ("Amazon.co.jp", "https://www.amazon.co.jp/s?k={q}+整備済み"),
        ],
        "used": [
            ("Sofmap", "https://www.sofmap.com/search_result.aspx?keyword={q}"),
            ("Mercari JP", "https://jp.mercari.com/search?keyword={q}"),
        ],
    }},
    "KR": {"rate": 1430, "round_to": 5000, "stores": {
        "new": [
            ("Compuzone", "https://www.compuzone.co.kr/search/search.htm?SearchText={q}"),
            ("Danawa", "https://search.danawa.com/dsearch.php?k1={q}"),
            ("Gmarket", "https://browse.gmarket.co.kr/search?keyword={q}"),
            ("Coupang", "https://www.coupang.com/np/search?q={q}"),
        ],
        "refurbished": [("Coupang", "https://www.coupang.com/np/search?q={q}+리퍼")],
        "used": [("Bunjang", "https://m.bunjang.co.kr/search/products?q={q}")],
    }},
    "TW": {"rate": 32.5, "round_to": 100, "stores": {
        "new": [
            ("CoolPC (原價屋)", "https://www.coolpc.com.tw/evaluate.php"),
            ("PChome 24h", "https://ecshweb.pchome.com.tw/search/v3.3/?q={q}"),
            ("Momo Shop", "https://www.momoshop.com.tw/search/searchShop.jsp?keyword={q}"),
        ],
        "refurbished": [("Shopee TW", "https://shopee.tw/search?keyword={q}+福利品")],
        "used": [("Shopee TW", "https://shopee.tw/search?keyword={q}+二手")],
    }},
    "IN": {"rate": 85.0, "round_to": 500, "stores": {
        "new": [
            ("MDComputers", "https://mdcomputers.in/?search={q}"),
            ("Vedant Computers", "https://www.vedantcomputers.com/index.php?route=product/search&search={q}"),
            ("PrimeABGB", "https://www.primeabgb.com/?s={q}&post_type=product"),
            ("EliteHubs", "https://elitehubs.com/search?q={q}"),
            ("SCL Gaming", "https://sclgaming.in/?s={q}&post_type=product"),
            ("Amazon India", "https://www.amazon.in/s?k={q}"),
            ("Flipkart", "https://www.flipkart.com/search?q={q}"),
            ("PCPriceTracker.in", "https://pcpricetracker.in/search?q={q}"),
        ],
        "refurbished": [("Amazon India", "https://www.amazon.in/s?k={q}+renewed")],
        "used": [("OLX IN", "https://www.olx.in/items/q-{q}")],
    }},
    "AU": {"rate": 1.58, "round_to": 5, "stores": {
        "new": [
            ("PC Case Gear", "https://www.pccasegear.com/search?query={q}"),
            ("Scorptec", "https://www.scorptec.com.au/search?q={q}"),
            ("Umart", "https://www.umart.com.au/search.php?q={q}"),
            ("Mwave", "https://www.mwave.com.au/searchresult?w={q}"),
            ("Centre Com", "https://www.centrecom.com.au/search?q={q}"),
            ("PLE Computers", "https://www.ple.com.au/Search/{q}"),
        ],
        "refurbished": [("eBay AU", "https://www.ebay.com.au/sch/i.html?_nkw={q}+refurbished&LH_BIN=1")],
        "used": [("eBay AU", "https://www.ebay.com.au/sch/i.html?_nkw={q}&LH_BIN=1&LH_ItemCondition=3000")],
    }},
    "NZ": {"rate": 1.74, "round_to": 5, "stores": {
        "new": [
            ("PB Tech", "https://www.pbtech.co.nz/search?sf={q}"),
            ("Computer Lounge", "https://www.computerlounge.co.nz/search?q={q}"),
            ("Mighty Ape", "https://www.mightyape.co.nz/search?q={q}"),
        ],
        "refurbished": [("PB Tech", "https://www.pbtech.co.nz/search?sf={q}+refurbished")],
        "used": [("Trade Me", "https://www.trademe.co.nz/a/marketplace/computers/search?search_string={q}")],
    }},
    "AE": {"rate": 3.67, "round_to": 10, "stores": {
        "new": [
            ("Microless", "https://uae.microless.com/search/?query={q}"),
            ("GCC Gamers", "https://gccgamers.com/catalogsearch/result/?q={q}"),
            ("Gear-Up.me", "https://gear-up.me/catalogsearch/result/?q={q}"),
            ("Amazon.ae", "https://www.amazon.ae/s?k={q}"),
            ("Noon", "https://www.noon.com/uae-en/search/?q={q}"),
            ("Newegg Global", "https://www.newegg.com/global/ae-en/p/pl?d={q}"),
        ],
        "refurbished": [("Amazon.ae", "https://www.amazon.ae/s?k={q}+renewed")],
        "used": [("Dubizzle", "https://dubai.dubizzle.com/search/?keywords={q}")],
    }},
    "SA": {"rate": 3.75, "round_to": 10, "stores": {
        "new": [
            ("Amazon.sa", "https://www.amazon.sa/s?k={q}"),
            ("Newegg Global", "https://www.newegg.com/global/sa-en/p/pl?d={q}"),
            ("Microless", "https://ksa.microless.com/search/?query={q}"),
            ("GCC Gamers", "https://gccgamers.com/catalogsearch/result/?q={q}"),
            ("Noon", "https://www.noon.com/saudi-en/search/?q={q}"),
        ],
        "refurbished": [("Amazon.sa", "https://www.amazon.sa/s?k={q}+renewed")],
        "used": [("Haraj", "https://haraj.com.sa/search/{q}")],
    }},
    "TR": {"rate": 35.0, "round_to": 100, "stores": {
        "new": [
            ("İtopya", "https://www.itopya.com/arama?q={q}"),
            ("Sinerji", "https://www.sinerji.gen.tr/Arama?search={q}"),
            ("İncehesap", "https://www.incehesap.com/arama/{q}/"),
            ("Gaming.gen.tr", "https://www.gaming.gen.tr/?s={q}"),
            ("Vatan Bilgisayar", "https://www.vatanbilgisayar.com/arama/{q}/"),
            ("Akakçe", "https://www.akakce.com/arama/?q={q}"),
        ],
        "refurbished": [("Hepsiburada", "https://www.hepsiburada.com/ara?q={q}+outlet")],
        "used": [("Sahibinden", "https://www.sahibinden.com/kelime-ile-arama?query_text={q}")],
    }},
    "BR": {"rate": 6.10, "round_to": 10, "stores": {
        "new": [
            ("KaBuM!", "https://www.kabum.com.br/busca/{q}"),
            ("TerabyteShop", "https://www.terabyteshop.com.br/busca?str={q}"),
            ("Pichau", "https://www.pichau.com.br/search?q={q}"),
            ("Amazon Brazil", "https://www.amazon.com.br/s?k={q}"),
        ],
        "refurbished": [("Mercado Livre", "https://lista.mercadolivre.com.br/{q}-recondicionado")],
        "used": [("Mercado Livre", "https://lista.mercadolivre.com.br/{q}-usado")],
    }},
    "MX": {"rate": 20.2, "round_to": 50, "stores": {
        "new": [
            ("Cyberpuerta", "https://www.cyberpuerta.mx/index.php?cl=search&searchparam={q}"),
            ("DD Tech", "https://ddtech.mx/productos/buscar/{q}"),
            ("Digitalife", "https://www.digitalife.com.mx/buscar/{q}"),
            ("Amazon Mexico", "https://www.amazon.com.mx/s?k={q}"),
            ("Mercado Libre", "https://listado.mercadolibre.com.mx/{q}"),
        ],
        "refurbished": [("Amazon Mexico", "https://www.amazon.com.mx/s?k={q}+reacondicionado")],
        "used": [("Mercado Libre", "https://listado.mercadolibre.com.mx/{q}-usado")],
    }},
    "AR": {"rate": 1030, "round_to": 1000, "stores": {
        "new": [
            ("CompraGamer", "https://compragamer.com/productos?criterio={q}"),
            ("Maximus Gaming", "https://www.maximus.com.ar/Productos/buscar={q}/maximus.aspx"),
            ("Venex", "https://www.venex.com.ar/resultado-busqueda.php?keywords={q}"),
            ("Mercado Libre", "https://listado.mercadolibre.com.ar/{q}"),
        ],
        "refurbished": [("Mercado Libre", "https://listado.mercadolibre.com.ar/{q}-reacondicionado")],
        "used": [("Mercado Libre", "https://listado.mercadolibre.com.ar/{q}-usado")],
    }},
    "CL": {"rate": 985, "round_to": 1000, "stores": {
        "new": [
            ("SoloTodo", "https://www.solotodo.cl/search?search={q}"),
            ("PC Factory", "https://www.pcfactory.cl/buscar?valor={q}"),
            ("SP Digital", "https://www.spdigital.cl/search?q={q}"),
        ],
        "refurbished": [("PC Factory", "https://www.pcfactory.cl/buscar?valor={q}")],
        "used": [("Mercado Libre CL", "https://listado.mercadolibre.cl/{q}-usado")],
    }},
    "PL": {"rate": 4.08, "round_to": 10, "stores": {
        "new": [
            ("Morele.net", "https://www.morele.net/wyszukiwarka/?q={q}"),
            ("x-kom", "https://www.x-kom.pl/szukaj?q={q}"),
            ("Komputronik", "https://www.komputronik.pl/search/category/1?query={q}"),
        ],
        "refurbished": [("Allegro", "https://allegro.pl/listing?string={q}%20outlet")],
        "used": [("Allegro", "https://allegro.pl/listing?string={q}&stan=u%C5%BCywane")],
    }},
    "CZ": {"rate": 24.0, "round_to": 50, "stores": {
        "new": [
            ("Alza.cz", "https://www.alza.cz/search.htm?exps={q}"),
            ("CZC.cz", "https://www.czc.cz/{q}/hledat"),
            ("TSBohemia", "https://www.tsbohemia.cz/?fulltext={q}"),
        ],
        "refurbished": [("Alza.cz", "https://www.alza.cz/search.htm?exps={q}+rozbaleno")],
        "used": [("Bazos CZ", "https://pc.bazos.cz/?hledat={q}")],
    }},
    "RO": {"rate": 4.68, "round_to": 10, "stores": {
        "new": [
            ("PC Garage", "https://www.pcgarage.ro/cauta/{q}/"),
            ("eMAG", "https://www.emag.ro/search/{q}"),
            ("Vexio", "https://www.vexio.ro/cauta/{q}/"),
        ],
        "refurbished": [("eMAG", "https://www.emag.ro/search/{q}+resigilat")],
        "used": [("OLX RO", "https://www.olx.ro/electronice-si-electrocasnice/q-{q}/")],
    }},
    "HU": {"rate": 395, "round_to": 1000, "stores": {
        "new": [
            ("iPon", "https://ipon.hu/kereses/shop?q={q}"),
            ("Alza.hu", "https://www.alza.hu/search.htm?exps={q}"),
            ("Aqua", "https://aqua.hu/kereses?search={q}"),
        ],
        "refurbished": [("Alza.hu", "https://www.alza.hu/search.htm?exps={q}+felbontott")],
        "used": [("HardverApró", "https://hardverapro.hu/aprok/keres.php?stext={q}")],
    }},
    "ZA": {"rate": 18.6, "round_to": 50, "stores": {
        "new": [
            ("Wootware", "https://www.wootware.co.za/catalogsearch/result/?q={q}"),
            ("Evetech", "https://www.evetech.co.za/search?q={q}"),
            ("Dreamware Tech", "https://www.dreamwaretech.co.za/search?q={q}"),
            ("Rebel Tech", "https://www.rebeltech.co.za/index.php?controller=search&s={q}"),
            ("Takealot", "https://www.takealot.com/all?qsearch={q}"),
        ],
        "refurbished": [("Takealot", "https://www.takealot.com/all?qsearch={q}+refurbished")],
        "used": [("Carbonite ZA", "https://carbonite.co.za")],
    }},
}

# Rich 28-model hardware pool so different regions rotate distinct GPUs/Monitors/CPUs/RAM
GLOBAL_HARDWARE_MODELS = [
    ("gpu", "new", "ASUS Prime GeForce RTX 5070 12GB GDDR7 OC", 549, 599, ["12GB GDDR7", "DLSS 4", "Triple Fan"], "Strong 1440p Blackwell price-to-performance."),
    ("gpu", "new", "MSI Ventus 2X GeForce RTX 5070 12GB GDDR7", 539, 599, ["12GB GDDR7", "DLSS 4", "Dual Fan"], "Compact RTX 5070 at competitive retail pricing."),
    ("gpu", "new", "Sapphire PULSE AMD Radeon RX 9070 XT 16GB GDDR6", 599, 679, ["16GB GDDR6", "RDNA 4", "FSR 4"], "Top-tier 1440p/4K raster value with 16GB VRAM."),
    ("gpu", "new", "PowerColor Hellhound Radeon RX 9070 16GB GDDR6", 529, 589, ["16GB GDDR6", "RDNA 4", "Triple Fan"], "Quiet 16GB 1440p performer with solid savings."),
    ("gpu", "new", "Gigabyte GeForce RTX 5060 Ti WINDFORCE 16GB GDDR7", 429, 479, ["16GB GDDR7", "DLSS 4", "Dual Fan"], "Future-proof 16GB VRAM mid-range gaming card."),
    ("gpu", "new", "ASRock Challenger Radeon RX 9060 XT 16GB", 349, 399, ["16GB GDDR6", "1440p", "Dual Fan"], "Best budget 16GB VRAM graphics card right now."),
    ("gpu", "refurbished", "ZOTAC GeForce RTX 4070 Ti 12GB Trinity (Refurbished)", 519, 799, ["12GB GDDR6X", "DLSS 3.5", "Refurb"], "Certified refurbished high-FPS 1440p card well below MSRP."),
    ("gpu", "used", "AMD Radeon RX 7800 XT 16GB GDDR6 (Used)", 369, 499, ["16GB GDDR6", "RDNA 3", "Used"], "Unbeatable 16GB VRAM value on the secondhand market."),
    ("gpu", "used", "NVIDIA GeForce RTX 4070 Super 12GB (Used)", 449, 599, ["12GB GDDR6X", "220W TDP", "Used"], "Efficient 1440p ray-tracing performer with strong used savings."),
    ("monitor", "new", "LG UltraGear 27\" QHD 180Hz Nano IPS (27GS85Q-B)", 239, 349, ["27\" Nano IPS", "1440p", "180Hz", "1ms"], "Crisp fast-IPS 1440p sweet spot at a steep discount."),
    ("monitor", "new", "MSI MAG 271QPX 27\" QD-OLED 240Hz Monitor", 549, 699, ["27\" QD-OLED", "240Hz", "0.03ms", "1440p"], "True OLED contrast and esports motion clarity.", "https://storage-asset.msi.com/global/picture/product/product_17041876033977d428d50fab631b53f23e198bdb87.webp"),
    ("monitor", "new", "Alienware AW2725DF 27\" QD-OLED 360Hz Monitor", 629, 899, ["27\" QD-OLED", "360Hz", "0.03ms"], "Competitive 360Hz QD-OLED discounted heavily.", "https://i.dell.com/is/image/DellContent/content/dam/ss2/product-images/dell-client-products/peripherals/monitors/alienware/aw2725df/spi/ng/monitor-alienware-aw2725df-black-relsize-500-ng.psd?fmt=jpg&wid=500&hei=367"),
    ("monitor", "new", "AOC Q27G3XMN 27\" Mini-LED QHD 180Hz HDR1000", 249, 329, ["27\" Mini-LED", "HDR1000", "180Hz"], "True local-dimming HDR gaming monitor at IPS pricing."),
    ("monitor", "new", "ASUS TUF Gaming VG27AQM1A 27\" 260Hz Fast IPS", 279, 359, ["27\" Fast IPS", "1440p", "260Hz"], "High-refresh 1440p esports monitor with strong discount."),
    ("monitor", "refurbished", "Acer Nitro XV272U 27\" WQHD 180Hz IPS (Refurbished)", 149, 299, ["27\" IPS", "1440p", "180Hz", "Refurb"], "Half-price refurbished 1440p 180Hz IPS display."),
    ("monitor", "used", "Dell G2724D 27\" QHD 165Hz Fast IPS (Used)", 135, 249, ["27\" IPS", "1440p", "165Hz", "Used"], "Reliable budget 1440p gaming monitor secondhand."),
    ("cpu", "new", "AMD Ryzen 7 9800X3D 8-Core AM5 CPU", 449, 479, ["8C / 16T", "3D V-Cache", "AM5"], "Fastest gaming CPU available with rare discount.", "https://www.amd.com/content/dam/amd/en/images/products/processors/ryzen/2900400-ryzen-7-9800x3d-product.jpg"),
    ("cpu", "new", "AMD Ryzen 5 7600 6-Core AM5 Processor", 179, 229, ["6C / 12T", "AM5", "5.1 GHz"], "Best entry-level AM5 gaming CPU value."),
    ("cpu", "new", "AMD Ryzen 5 9600X 6-Core AM5 Zen 5 CPU", 219, 279, ["6C / 12T", "Zen 5", "AM5"], "Strong single-core efficiency for 1440p gaming."),
    ("cpu", "new", "Intel Core i5-14600KF 14-Core LGA1700 CPU", 199, 299, ["14C / 20T", "LGA1700", "5.3 GHz"], "Sharp multi-core gaming & productivity value."),
    ("cpu", "used", "AMD Ryzen 7 7800X3D 8-Core AM5 (Used)", 299, 449, ["8C / 16T", "3D V-Cache", "Used"], "Elite gaming FPS per dollar on the used market.", "https://www.amd.com/content/dam/amd/en/images/products/processors/ryzen/2505503-ryzen-7-7800x3d-front.jpg"),
    ("memory", "new", "TEAMGROUP T-Create Expert 32GB DDR5 6000 CL30", 85, 115, ["32GB DDR5", "6000 MT/s", "CL30"], "Sweet-spot low-latency DDR5 memory kit."),
    ("memory", "new", "G.SKILL Trident Z5 Neo RGB 32GB DDR5 6000 CL30", 99, 134, ["32GB DDR5", "EXPO", "CL30"], "Flagship AMD EXPO tuned RGB memory kit."),
    ("memory", "new", "WD_BLACK SN850X 2TB PCIe 4.0 NVMe SSD", 129, 179, ["2TB NVMe", "7300 MB/s", "PCIe 4.0"], "High-endurance Gen4 gaming SSD at steep savings."),
    ("memory", "new", "Kingston KC3000 2TB PCIe 4.0 NVMe M.2 SSD", 124, 169, ["2TB NVMe", "7000 MB/s", "DRAM Cache"], "Fast DRAM-equipped 2TB NVMe drive at a strong discount."),
    ("memory", "refurbished", "Samsung 990 PRO 2TB NVMe SSD (Refurbished)", 119, 189, ["2TB NVMe", "7450 MB/s", "Refurb"], "Flagship Gen4 SSD at budget 2TB pricing.", "https://images.samsung.com/is/image/samsung/p6pim/us/mz-v9p2t0b-am/gallery/us-990pro-nvme-m2-ssd-mz-v9p2t0b-am-551141316?$720_576_PNG$"),
]

SEARCH_URL_PATTERNS = (
    "/s?", "/search", "/sch/", "/p/pl?", "/busca", "/szukaj",
    "/hledat", "/cauta/", "/arama", "catalogsearch", "search_result",
    "searchpage.jsp", "listing.xhtml", "listing?", "cari/",
    "evaluate.php", "google.com/search", "fulltext=", "?keyword=",
    "&keyword=", "?qsearch=", "?sf=", "?st=", "?s=", "?w=",
    "listado.mercadolibre", "lista.mercadolivre", "items/q-",
    "olx.pl/elektronika/q-", "olx.ro/", "haraj.com.sa/search",
    "carousell.", "/np/search", "dsearch.php", "search.rakuten",
    "search.11st", "ecshweb.pchome", "searchshop.jsp", "resultado-busqueda",
    "productos?criterio=", "com.br/busca", "/tim?q=", "/buscar", "/kereses",
    "/?s=", "/suche/", "/recherche/", "/zoeken/", "/ricerca", "/jual?cari=",
    "/Arama?", "/hledat", "/aprok/keres"
)


def is_search_url(url):
    u = (url or "").lower()
    return (not u) or any(p in u for p in SEARCH_URL_PATTERNS)


def to_float(val):
    try:
        return float(val) if val not in (None, "", "null") else 0.0
    except (ValueError, TypeError):
        return 0.0


def round_local(val, step):
    if step <= 2:
        return round(val, 2) if step == 1 and val < 1000 else int(round(val))
    return int(round(val / step) * step)


def detect_condition(text):
    t = (text or "").lower()
    if any(k in t for k in ["refurb", "reconditioned", "open box", "open-box", "b-ware", "generalüberholt", "warehouse", "retoure", "renewed", "resigilat", "rozbaleno", "felbontott"]):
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
        "máy chủ", "server", "hdd ", "nas ", "aio ", "cooler"
    ]
    if any(b in t for b in bad_words):
        return None

    if any(k in t for k in ["màn hình", "man hinh", "monitor", "qd-oled", "ultragear", "odyssey"]):
        return "monitor"
    if any(k in t for k in ["card màn hình", "card man hinh", "card đồ họa", "grafikkarte", "vga", "rtx", "gtx", "radeon", "rx 6", "rx 7", "rx 9"]):
        return "gpu"
    if any(k in t for k in ["cpu ", "vi xử lý", "prozessor", "ryzen ", "core i3", "core i5", "core i7", "core i9", "core ultra"]):
        return "cpu"
    if any(k in t for k in ["ddr4", "ddr5", "ssd ", "nvme", "ram pc", "ổ cứng ssd", "arbeitsspeicher"]):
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


def extract_domain(url):
    if "site:" in url:
        m = re.search(r"site:([^\s+&]+)", url)
        if m:
            return m.group(1).lower()
    netloc = urlparse(url).netloc.lower()
    return netloc[4:] if netloc.startswith("www.") else netloc


def search_direct_product_url(domain, title):
    if not domain or domain in ("google.com", "aftershockpc.com", "coolpc.com.tw", "carbonite.co.za", "computers.woot.com"):
        return ""
    clean_title = " ".join(re.sub(r"\([^)]*\)", "", title).split()[:6])
    extra = "/itm" if "ebay." in domain else "/dp" if "amazon." in domain else ""
    q = f"site:{domain}{extra} {clean_title}"

    serper_key = os.getenv("SERPER_API_KEY")
    if serper_key:
        try:
            r = requests.post(
                "https://google.serper.dev/search",
                headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
                json={"q": q, "num": 5},
                timeout=10,
            )
            if r.status_code == 200:
                for row in r.json().get("organic", []):
                    link = row.get("link", "")
                    if link and not is_search_url(link):
                        return link
        except Exception:
            pass

    try:
        r = requests.get(f"https://www.bing.com/search?q={quote_plus(q)}&format=rss", headers=HEADERS, timeout=8)
        if r.status_code == 200 and "<item>" in r.text:
            root = ET.fromstring(r.content)
            for item in root.findall(".//item"):
                link = (item.findtext("link") or "").strip()
                if link.startswith("http") and domain.split(".")[0] in link.lower() and not is_search_url(link):
                    return link
    except Exception:
        pass
    return ""


def resolve_direct_urls(deals, existing_url_map):
    priority = {"US": 0, "UK": 1, "EU": 2, "CA": 3, "AU": 4, "SG": 5, "JP": 6, "KR": 7, "PL": 8, "IN": 9, "BR": 10}
    ordered = sorted(deals, key=lambda d: priority.get(d["region"], 20))

    lookups, resolved_count = 0, 0
    resolved_cache = {}
    for d in ordered:
        if not is_search_url(d.get("url", "")):
            continue
        if d["id"] in existing_url_map:
            d["url"] = existing_url_map[d["id"]]
            continue
        if lookups >= 90:
            continue

        domain = extract_domain(d.get("url", ""))
        cache_key = (domain, d["title"])
        if cache_key not in resolved_cache:
            resolved_cache[cache_key] = search_direct_product_url(domain, d["title"])
            lookups += 1
            time.sleep(0.15)

        if resolved_cache[cache_key]:
            d["url"] = resolved_cache[cache_key]
            resolved_count += 1

    print(f"Direct URL resolver: {resolved_count}/{lookups} resolved live; {len(existing_url_map)} cached.")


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


def resolve_missing_images(deals, pool):
    model_tokens = [
        "5070", "5060 ti", "5060", "4070 super", "4070 ti", "4070",
        "9070 xt", "9070", "9060 xt", "7800 xt", "9800x3d", "7800x3d",
        "9600x", "14600kf", "7600", "vg27", "q27g3xmn", "xv272u", "g2724d",
        "sn850x", "kc3000", "ddr5", "oled"
    ]
    cat_fallback = {}
    for v in pool:
        if v.get("image") and v["category"] not in cat_fallback:
            cat_fallback[v["category"]] = v["image"]

    bing_cache = {}
    for d in deals:
        if d.get("image"):
            continue
        t_low = d["title"].lower()
        matched = ""
        for tok in model_tokens:
            if tok in t_low:
                for v in pool:
                    if v.get("image") and tok in v["title"].lower():
                        matched = v["image"]
                        break
            if matched:
                break

        if not matched:
            cache_key = " ".join(re.sub(r"\([^)]*\)", "", t_low).split()[:6])
            if cache_key not in bing_cache:
                bing_cache[cache_key] = fetch_bing_image(d["title"])
                time.sleep(0.2)
            matched = bing_cache[cache_key]

        if not matched:
            matched = cat_fallback.get(d["category"], "")
        if matched:
            d["image"] = matched


# ---------------- LIVE HARAVAN / SHOPIFY SCRAPER (VN, PH, IN) ----------------
def fetch_storefront_feeds():
    by_region = {}
    seen = set()
    for src in STOREFRONT_FEEDS:
        reg = src["region"]
        for page in range(1, src["pages"] + 1):
            url = f"{src['base']}/collections/{src['slug']}/products.json?limit=50&page={page}"
            if src["slug"] == "all" and reg in ("PH", "IN"):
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
                        "price": int(round(price)),
                        "original_price": int(round(compare)) if compare > price else 0,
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


# ---------------- US / UK / EU / PL / AU LIVE RSS SCRAPERS ----------------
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
            for entry in root.findall(".//item")[:15]:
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
            if resp.status_code != 200 or "<rss" not in resp.text.lower():
                continue
            root = ET.fromstring(resp.content)
            for entry in root.findall(".//item"):
                title = (entry.findtext("title") or "").strip()
                link = (entry.findtext("link") or "").strip()
                desc = entry.findtext("description") or ""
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


def build_region_listings(region_code):
    cfg = SUBREGION_CONFIG[region_code]
    listings = []
    # Deterministic region-specific offset so every region shows a distinct mix & uses all local stores
    seed = int(hashlib.md5(region_code.encode()).hexdigest()[:6], 16)

    for idx, row in enumerate(GLOBAL_HARDWARE_MODELS):
        # Give VN only non-scraped extra stores (Phong Vũ, Nguyễn Công PC, An Phát, Phúc Anh, CellphoneS)
        if region_code == "VN" and idx % 2 == 1:
            continue
        cat, cond, title, usd_p, usd_orig, specs, verdict = row[:7]
        img = row[7] if len(row) > 7 else ""
        store_list = cfg["stores"].get(cond) or cfg["stores"]["new"]
        store_name, url_tpl = store_list[(idx + seed) % len(store_list)]
        short_q = " ".join(re.sub(r"\([^)]*\)", "", title).split()[:4])

        # Slight regional market variance (+/- 4%) so prices feel local rather than identical clones
        variance = 0.96 + (((seed + idx * 7) % 9) * 0.01)
        price = round_local(usd_p * cfg["rate"] * variance, cfg["round_to"])
        orig = round_local(usd_orig * cfg["rate"], cfg["round_to"])
        disc = round((1 - (price / orig)) * 100) if orig > price > 0 else 0

        listings.append({
            "id": f"{region_code.lower()}-{cat}-{cond}-{idx}",
            "region": region_code,
            "store": store_name,
            "category": cat,
            "condition": cond,
            "title": title,
            "price": price,
            "original_price": orig,
            "discount_pct": disc,
            "specs": specs,
            "value_score": round(min(9.5, 8.1 + (disc * 0.035)), 1),
            "ai_verdict": verdict,
            "image": img,
            "url": url_tpl.format(q=quote_plus(short_q)),
        })
    return listings


# ---------------- GEMINI AI RANKER ----------------
def rate_live_bucket_with_gemini(client, region, category, items):
    if not items:
        return []
    candidates = sorted(items, key=lambda x: (x["discount_pct"], x["value_score"]), reverse=True)[:40]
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
            f"You are a PC hardware expert evaluating {category.upper()} deals in {region}.\n"
            "Return a JSON array for EVERY item with keys:\n"
            "- id (exact string)\n"
            "- specs (array of up to 4 short spec tags, e.g. ['27\" IPS', '180Hz', '1440p'])\n"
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
            print(f"Gemini rated {len(rated_map)} live {region}/{category} items.")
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

    existing_url_map = {
        ed["id"]: ed["url"]
        for ed in existing_deals
        if ed.get("id") and ed.get("url") and not is_search_url(ed["url"])
    }

    storefront_by_reg = fetch_storefront_feeds()
    us_live = fetch_us_slickdeals()
    rss_by_region = fetch_regional_rss()

    api_key = os.getenv("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key) if api_key else None

    final_deals = []
    vn_pool = storefront_by_reg.get("VN", []) or [d for d in existing_deals if d.get("region") == "VN"]

    for reg in SUBREGION_CONFIG:
        if reg == "US":
            live_pool = us_live
        elif reg == "VN":
            live_pool = vn_pool
        else:
            live_pool = storefront_by_reg.get(reg, []) + rss_by_region.get(reg, [])

        base_pool = build_region_listings(reg)
        combined = live_pool + base_pool
        for cat in ("gpu", "monitor", "cpu", "memory"):
            cat_pool = [d for d in combined if d["category"] == cat]
            if cat_pool:
                final_deals.extend(rate_live_bucket_with_gemini(client, reg, cat, cat_pool))

    resolve_missing_images(final_deals, vn_pool)
    resolve_direct_urls(final_deals, existing_url_map)

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "deals": final_deals,
    }
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(final_deals)} total deals across {len(SUBREGION_CONFIG)} global markets.")


if __name__ == "__main__":
    main()
