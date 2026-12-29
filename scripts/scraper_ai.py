def detect_category(title, default_cat="auto"):
    t = (title or "").lower().strip()
    if re.search(r"^(pc |bộ pc|bộ máy|máy bộ|máy chủ|combo |laptop)", t):
        return None
    bad_words = [
        "laptop", "notebook", "macbook", "máy tính xách tay", "arm ", "giá treo", "tay đỡ",
        "cáp ", "dây ", "cable", "tản nhiệt", "keo tản", "vệ sinh", "desk", "chair",
        "giá đỡ", "riser", "vỏ máy", "chuột ", "bàn phím", "tai nghe", "mouse", "keyboard",
        "ghế ", "balo", "túi ", "lót chuột", "soundbar", "speaker", "webcam", "prebuilt",
        "desktop pc", "gaming pc", "mini pc", "tiny pc", "all-in-one", "mainboard", "bo mạch",
        "máy chủ", "server", "hdd ", "nas ", "aio ", "cooler", "mousepad", "mouse pad",
        "thinkpad", "ideapad", "thinkcentre", "omnibook", "omen", "legion", "swift go",
        "acemagic", "beelink", "minisforum", "mac mini", "handheld", "msi claw",
        "iphone", "ipad", "galaxy s", "football manager", "playstation", "xbox", "nintendo",
        "windows 11", "win 11"
    ]
    if any(b in t for b in bad_words):
        return None
    # Reject full systems that advertise both RAM + SSD together
    if re.search(r"\b\d+gb\b.*(ram|ddr)", t) and re.search(r"\b(256gb|512gb|1tb|2tb)\b.*ssd", t):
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
