const ghUser = location.hostname.endsWith(".github.io")
  ? location.hostname.replace(".github.io", "")
  : "PricesPulse";
const ghRepo = location.pathname.split("/").filter(Boolean)[0] || "PricesPulse";
const RAW_DEALS_URL = `https://raw.githubusercontent.com/${ghUser}/${ghRepo}/main/data/deals.json`;

const CURRENCY_CONFIG = {
  VN: { locale: "vi-VN", currency: "VND", maxDigits: 0 },
  PH: { locale: "en-PH", currency: "PHP", maxDigits: 0 },
  MY: { locale: "ms-MY", currency: "MYR", maxDigits: 0 },
  CN: { locale: "zh-CN", currency: "CNY", maxDigits: 0 },
  IN: { locale: "en-IN", currency: "INR", maxDigits: 0 },
  US: { locale: "en-US", currency: "USD", maxDigits: 2 },
  AU: { locale: "en-AU", currency: "AUD", maxDigits: 2 },
  NZ: { locale: "en-NZ", currency: "NZD", maxDigits: 2 }
};

const MODE_CATEGORIES = {
  pc: [
    ["all", "All Hardware"],
    ["monitor", "Monitors"],
    ["gpu", "GPUs"],
    ["cpu", "CPUs"],
    ["memory", "RAM / SSD"]
  ],
  mobile: [
    ["all", "All Devices"],
    ["laptop", "Gaming Laptops"],
    ["handheld", "Handhelds"],
    ["phone", "Phones"]
  ]
};

const MODE_SPEC_FILTERS = {
  pc: [
    ["all", "All Specs"],
    ["oled", "✨ Budget OLED"],
    ["dualmode", "🔀 Dual-Mode"],
    ["miniled", "💎 Mini-LED"],
    ["esports", "⚡ 240Hz+ Esports"],
    ["vram16", "🎮 16GB+ VRAM"],
    ["x3d", "🚀 X3D / Best CPU"]
  ],
  mobile: [
    ["all", "All Specs"],
    ["oled", "✨ OLED Display"],
    ["z1e", "🎮 Z1E / Extreme"],
    ["rtx", "💻 RTX Gaming"],
    ["flagship", "📱 Flagship Chip"]
  ]
};

const STORE_DIRECTORY = {
  VN: {
    pc: [["GearVN", "https://gearvn.com"], ["Tin Học Ngôi Sao", "https://tinhocngoisao.com"], ["MemoryZone", "https://memoryzone.com.vn"], ["Phong Vũ", "https://phongvu.vn"], ["Nguyễn Công PC", "https://nguyencongpc.vn"], ["An Phát", "https://www.anphatpc.com.vn"], ["Phúc Anh", "https://www.phucanh.vn"]],
    mobile: [["CellphoneS", "https://cellphones.com.vn"], ["Thế Giới Di Động", "https://www.thegioididong.com"], ["FPT Shop", "https://fptshop.com.vn"], ["Hoàng Hà Mobile", "https://hoanghamobile.com"], ["Di Động Việt", "https://didongviet.vn"], ["GearVN (Laptop/Handheld)", "https://gearvn.com"], ["MemoryZone", "https://memoryzone.com.vn"]]
  },
  PH: {
    pc: [["DataBlitz", "https://ecommerce.datablitz.com.ph"], ["PC Express", "https://pcx.com.ph"], ["DynaQuest PC", "https://dynaquestpc.com"], ["EasyPC", "https://easypc.com.ph"]],
    mobile: [["DataBlitz (Handhelds)", "https://ecommerce.datablitz.com.ph"], ["Beyond the Box", "https://beyondthebox.ph"], ["Kimstore", "https://www.kimstore.com"], ["PC Express (Laptops)", "https://pcx.com.ph"], ["Shopee PH", "https://shopee.ph"]]
  },
  MY: {
    pc: [["IdealTech", "https://idealtech.com.my"], ["TMT", "https://www.tmt.my"], ["CZone", "https://www.czone.com.my"], ["Lazada MY", "https://www.lazada.com.my"]],
    mobile: [["DirectD", "https://www.directd.com.my"], ["Switch MY", "https://www.switch.com.my"], ["TMT (Laptops)", "https://www.tmt.my"], ["Shopee MY", "https://shopee.com.my"], ["Lazada MY", "https://www.lazada.com.my"]]
  },
  CN: {
    pc: [["JD.com (京东)", "https://www.jd.com"], ["Taobao (淘宝)", "https://www.taobao.com"], ["Tmall (天猫)", "https://www.tmall.com"], ["Pinduoduo (拼多多)", "https://www.pinduoduo.com"], ["SMZDM (什么值得买)", "https://www.smzdm.com"]],
    mobile: [["JD.com (京东)", "https://www.jd.com"], ["Tmall (天猫)", "https://www.tmall.com"], ["Pinduoduo (拼多多)", "https://www.pinduoduo.com"], ["Taobao (淘宝)", "https://www.taobao.com"], ["SMZDM (什么值得买)", "https://www.smzdm.com"], ["Xianyu (闲鱼 Used)", "https://www.goofish.com"]]
  },
  IN: {
    pc: [["MDComputers", "https://mdcomputers.in"], ["Vedant Computers", "https://www.vedantcomputers.com"], ["PrimeABGB", "https://www.primeabgb.com"], ["EliteHubs", "https://elitehubs.com"], ["SCL Gaming", "https://sclgaming.in"], ["PCPriceTracker.in", "https://pcpricetracker.in"]],
    mobile: [["Flipkart", "https://www.flipkart.com"], ["Amazon India", "https://www.amazon.in"], ["Croma", "https://www.croma.com"], ["Reliance Digital", "https://www.reliancedigital.in"], ["Cashify (Refurb)", "https://www.cashify.in"]]
  },
  US: {
    pc: [["Micro Center", "https://www.microcenter.com"], ["Amazon US", "https://www.amazon.com"], ["Newegg", "https://www.newegg.com"], ["Best Buy", "https://www.bestbuy.com"], ["B&H Photo", "https://www.bhphotovideo.com"], ["eBay", "https://www.ebay.com"]],
    mobile: [["Best Buy", "https://www.bestbuy.com"], ["Amazon US", "https://www.amazon.com"], ["Swappa (Used Phones)", "https://swappa.com"], ["Back Market (Refurb)", "https://www.backmarket.com"], ["eBay", "https://www.ebay.com"], ["B&H Photo", "https://www.bhphotovideo.com"]]
  },
  AU: {
    pc: [["PC Case Gear", "https://www.pccasegear.com"], ["Scorptec", "https://www.scorptec.com.au"], ["Umart", "https://www.umart.com.au"], ["Mwave", "https://www.mwave.com.au"], ["Centre Com", "https://www.centrecom.com.au"], ["PLE Computers", "https://www.ple.com.au"]],
    mobile: [["JB Hi-Fi", "https://www.jbhifi.com.au"], ["Amazon AU", "https://www.amazon.com.au"], ["Harvey Norman", "https://www.harveynorman.com.au"], ["Reebelo (Refurb)", "https://reebelo.com.au"], ["Scorptec (Laptops)", "https://www.scorptec.com.au"]]
  },
  NZ: {
    pc: [["PB Tech", "https://www.pbtech.co.nz"], ["Computer Lounge", "https://www.computerlounge.co.nz"], ["Mighty Ape", "https://www.mightyape.co.nz"]],
    mobile: [["PB Tech", "https://www.pbtech.co.nz"], ["JB Hi-Fi NZ", "https://www.jbhifi.co.nz"], ["Noel Leeming", "https://www.noelleeming.co.nz"], ["Mighty Ape", "https://www.mightyape.co.nz"]]
  }
};

let allDeals = [];
let activeMode = "pc";
let activeCategory = "all";
let activeSpec = "all";
let activeCondition = "all";
let activeStore = "all";

const modeSlider = document.getElementById("modeSlider");
const taglineText = document.getElementById("taglineText");
const regionSelect = document.getElementById("regionSelect");
const searchInput = document.getElementById("searchInput");
const sortSelect = document.getElementById("sortSelect");
const minPriceInput = document.getElementById("minPrice");
const maxPriceInput = document.getElementById("maxPrice");
const hidePrebuiltsInput = document.getElementById("hidePrebuilts");
const prebuiltWrap = document.getElementById("prebuiltWrap");
const categoryPillsEl = document.getElementById("categoryPills");
const specPillsEl = document.getElementById("specPills");
const storePillsEl = document.getElementById("storePills");
const dealsList = document.getElementById("dealsList");
const resultsCount = document.getElementById("resultsCount");
const lastUpdatedEl = document.getElementById("lastUpdated");

function getItemMode(item) {
  if (item.mode) return item.mode;
  return ["laptop", "handheld", "phone"].includes(item.category) ? "mobile" : "pc";
}

function isPrebuiltOrSystem(item) {
  if (item.is_prebuilt) return true;
  const text = `${item.title || ""} ${(item.specs || []).join(" ")}`.toLowerCase();
  const patterns = [
    /\bprebuilt\b/, /\bdesktop pc\b/, /\bgaming pc\b/, /\bmini pc\b/, /\btiny pc\b/,
    /\ball-in-one\b/, /\bmáy bộ\b/, /\bbộ pc\b/, /\bpc gaming\b/, /\bmáy chủ\b/,
    /\bserver\b/, /\bworkstation\b/, /\bthinkcentre\b/, /\bwindows 11\b/, /\bwin 11\b/,
    /整机/, /台式机/
  ];
  return patterns.some((rx) => rx.test(text));
}

function matchesSpecFilter(item, specKey) {
  if (specKey === "all") return true;
  const text = `${item.title || ""} ${(item.specs || []).join(" ")} ${item.ai_verdict || ""}`.toLowerCase();
  if (specKey === "oled") return /oled|amoled/.test(text);
  if (specKey === "dualmode") return /dual[- ]?mode|4k\s*160hz|4k\s*144hz|540hz.*720hz|uhd\s*165hz/.test(text);
  if (specKey === "miniled") return /mini[- ]?led|hdr1000/.test(text);
  if (specKey === "esports") return /(240|260|280|300|310|320|360|420|540)\s*hz/.test(text);
  if (specKey === "vram16") return item.category === "gpu" && /\b(16gb|20gb|24gb|32gb|16g)\b/.test(text);
  if (specKey === "x3d") return item.category === "cpu" && /x3d|v-cache|12400f|14400f|7500f|7600\b/.test(text);
  if (specKey === "z1e") return /z1 extreme|z2|ryzen ai|steam deck|oled/.test(text);
  if (specKey === "rtx") return /rtx\s*(40|50)/.test(text);
  if (specKey === "flagship") return /snapdragon 8|a1[789]|tensor|dimensity 9/.test(text);
  return true;
}

function formatMoney(amount, region) {
  const cfg = CURRENCY_CONFIG[region] || CURRENCY_CONFIG.US;
  return new Intl.NumberFormat(cfg.locale, {
    style: "currency",
    currency: cfg.currency,
    maximumFractionDigits: cfg.maxDigits
  }).format(amount);
}

function updateModeUI() {
  const isMobile = activeMode === "mobile";
  document.body.classList.toggle("mode-mobile", isMobile);
  modeSlider.classList.toggle("mobile-active", isMobile);
  document.querySelectorAll(".mode-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.mode === activeMode);
  });

  taglineText.textContent = isMobile
    ? "AI-ranked handhelds, gaming laptops & phones"
    : "AI-ranked PC parts & monitor deals";

  searchInput.placeholder = isMobile
    ? "Search ROG Ally, Steam Deck, RTX laptop, iPhone, Galaxy..."
    : "Search RTX 5070, OLED, Dual-Mode, GearVN, JD...";

  if (prebuiltWrap) prebuiltWrap.style.display = isMobile ? "none" : "inline-flex";

  categoryPillsEl.innerHTML = MODE_CATEGORIES[activeMode].map(([val, label]) =>
    `<button class="pill ${activeCategory === val ? "active" : ""}" data-cat="${val}">${label}</button>`
  ).join("");

  specPillsEl.innerHTML = MODE_SPEC_FILTERS[activeMode].map(([val, label]) =>
    `<button class="spec-pill ${activeSpec === val ? "active" : ""}" data-spec="${val}">${label}</button>`
  ).join("");
}

function updateStorePills() {
  const region = regionSelect.value;
  const stores = [...new Set(
    allDeals.filter((d) => d.region === region && getItemMode(d) === activeMode).map((d) => d.store)
  )].sort();

  const buttons = [`<button class="store-pill ${activeStore === "all" ? "active" : ""}" data-store="all">All Stores</button>`];
  stores.forEach((st) => {
    buttons.push(`<button class="store-pill ${activeStore === st ? "active" : ""}" data-store="${escapeHtml(st)}">${escapeHtml(st)}</button>`);
  });
  storePillsEl.innerHTML = buttons.join("");
}

async function loadDeals() {
  try {
    let res = await fetch(`${RAW_DEALS_URL}?t=${Date.now()}`);
    if (!res.ok) res = await fetch(`./data/deals.json?t=${Date.now()}`);
    if (!res.ok) throw new Error("Failed to load deals.json");
    const payload = await res.json();
    allDeals = payload.deals || [];
    if (payload.updated_at) {
      const dt = new Date(payload.updated_at);
      lastUpdatedEl.textContent = `Updated: ${dt.toLocaleString()}`;
    }
  } catch (err) {
    console.warn("Failed to fetch deals.json:", err);
    allDeals = [];
  }
  updateModeUI();
  updateStorePills();
  renderDeals();
}

function renderDeals() {
  const region = regionSelect.value;
  const query = searchInput.value.trim().toLowerCase();
  const minP = parseFloat(minPriceInput.value);
  const maxP = parseFloat(maxPriceInput.value);
  const sortMode = sortSelect.value;
  const hidePrebuilts = activeMode === "pc" && hidePrebuiltsInput && hidePrebuiltsInput.checked;

  const modeDeals = allDeals.filter((item) => item.region === region && getItemMode(item) === activeMode);

  if (modeDeals.length === 0) {
    const dirObj = STORE_DIRECTORY[region] || {};
    const dir = dirObj[activeMode] || dirObj.pc || [];
    const modeLabel = activeMode === "mobile" ? "handheld, laptop, or phone" : "PC & monitor";
    resultsCount.textContent = `0 live auto-scraped ${modeLabel} deals in ${region}`;
    const linksHtml = dir.map(([name, url]) =>
      `<a class="buy-btn" style="width:auto;margin:6px;" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(name)} ↗</a>`
    ).join("");
    dealsList.innerHTML = `
      <div class="empty-state">
        <p style="margin-bottom:14px;color:var(--text-main);font-weight:600;">
          No live auto-scraped ${modeLabel} deals available in ${escapeHtml(region)} right now.
        </p>
        <p style="margin-bottom:16px;">Jump straight to the top ${modeLabel} stores in ${escapeHtml(region)}:</p>
        <div style="display:flex;flex-wrap:wrap;justify-content:center;">${linksHtml}</div>
      </div>`;
    return;
  }

  let filtered = modeDeals.filter((item) => {
    const cond = (item.condition || "new").toLowerCase();
    if (hidePrebuilts && isPrebuiltOrSystem(item)) return false;
    if (activeCategory !== "all" && item.category !== activeCategory) return false;
    if (!matchesSpecFilter(item, activeSpec)) return false;
    if (activeCondition !== "all" && cond !== activeCondition) return false;
    if (activeStore !== "all" && item.store !== activeStore) return false;
    if (!isNaN(minP) && item.price < minP) return false;
    if (!isNaN(maxP) && item.price > maxP) return false;

    if (query) {
      const haystack = [
        item.title,
        item.store,
        item.category,
        cond,
        ...(item.specs || [])
      ].join(" ").toLowerCase();
      if (!haystack.includes(query)) return false;
    }
    return true;
  });

  filtered.sort((a, b) => {
    if (sortMode === "value_desc") return (b.value_score || 0) - (a.value_score || 0);
    if (sortMode === "discount_desc") return (b.discount_pct || 0) - (a.discount_pct || 0);
    if (sortMode === "price_asc") return a.price - b.price;
    if (sortMode === "price_desc") return b.price - a.price;
    return 0;
  });

  resultsCount.textContent = `Showing ${filtered.length} real deal${filtered.length === 1 ? "" : "s"} in ${region}`;

  if (filtered.length === 0) {
    dealsList.innerHTML = `<div class="empty-state">No deals match your filters right now. Try switching Value Specs, Store, or Condition!</div>`;
    return;
  }

  dealsList.innerHTML = filtered.map((deal, index) => {
    const cond = (deal.condition || "new").toLowerCase();
    const condLabel = cond === "refurbished" ? "Refurbished" : cond === "used" ? "Used" : "New";
    const condClass = `cond-${cond}`;
    const isTopPick = sortMode === "value_desc" && index < 3 && (deal.value_score || 0) >= 8.5;
    const scoreClass = (deal.value_score || 0) >= 8.5 ? "score-high" : "score-mid";
    const specsHtml = (deal.specs || [])
      .slice(0, 5)
      .map((s) => `<span class="spec-tag">${escapeHtml(s)}</span>`)
      .join("");

    const hasOldPrice = deal.original_price && deal.original_price > deal.price;

    return `
      <article class="deal-card ${isTopPick ? "top-pick" : ""}">
        <div class="deal-img-box">
          <img
            src="${escapeHtml(deal.image || "")}"
            alt="${escapeHtml(deal.title)}"
            loading="lazy"
            onerror="this.src='https://placehold.co/200x200/faf6f2/1e3766?text=${encodeURIComponent(deal.store || "Tech")}'"
          />
        </div>

        <div class="deal-info">
          <div class="deal-badges">
            <span class="store-badge">${escapeHtml(deal.store)}</span>
            <span class="cond-badge ${condClass}">${condLabel}</span>
            ${isTopPick ? `<span class="top-tag">🔥 Top Value Pick</span>` : ""}
          </div>
          <h2 class="deal-title">${escapeHtml(deal.title)}</h2>
          <div class="specs-row">${specsHtml}</div>
          ${deal.ai_verdict ? `<p class="ai-verdict">🤖 ${escapeHtml(deal.ai_verdict)}</p>` : ""}
        </div>

        <div class="deal-action">
          <span class="ai-score ${scoreClass}">★ ${(deal.value_score || 7.5).toFixed(1)}/10 Value</span>
          <div class="price-block">
            <div class="current-price">${formatMoney(deal.price, region)}</div>
            ${hasOldPrice ? `
              <div class="old-price-row">
                <span class="old-price">${formatMoney(deal.original_price, region)}</span>
                <span class="discount-pct">-${deal.discount_pct || Math.round((1 - deal.price / deal.original_price) * 100)}%</span>
              </div>
            ` : ""}
          </div>
          <a class="buy-btn" href="${escapeHtml(deal.url)}" target="_blank" rel="noopener noreferrer">
            View Deal ↗
          </a>
        </div>
      </article>
    `;
  }).join("");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

modeSlider.addEventListener("click", (e) => {
  const btn = e.target.closest(".mode-btn");
  if (!btn || btn.dataset.mode === activeMode) return;
  activeMode = btn.dataset.mode;
  activeCategory = "all";
  activeSpec = "all";
  activeStore = "all";
  updateModeUI();
  updateStorePills();
  renderDeals();
});

categoryPillsEl.addEventListener("click", (e) => {
  if (!e.target.classList.contains("pill")) return;
  document.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
  e.target.classList.add("active");
  activeCategory = e.target.dataset.cat;
  renderDeals();
});

specPillsEl.addEventListener("click", (e) => {
  if (!e.target.classList.contains("spec-pill")) return;
  document.querySelectorAll(".spec-pill").forEach((p) => p.classList.remove("active"));
  e.target.classList.add("active");
  activeSpec = e.target.dataset.spec;
  renderDeals();
});

document.getElementById("conditionPills").addEventListener("click", (e) => {
  if (!e.target.classList.contains("cond-pill")) return;
  document.querySelectorAll(".cond-pill").forEach((p) => p.classList.remove("active"));
  e.target.classList.add("active");
  activeCondition = e.target.dataset.cond;
  renderDeals();
});

storePillsEl.addEventListener("click", (e) => {
  if (!e.target.classList.contains("store-pill")) return;
  document.querySelectorAll(".store-pill").forEach((p) => p.classList.remove("active"));
  e.target.classList.add("active");
  activeStore = e.target.dataset.store;
  renderDeals();
});

regionSelect.addEventListener("change", () => {
  activeStore = "all";
  updateStorePills();
  renderDeals();
});

if (hidePrebuiltsInput) hidePrebuiltsInput.addEventListener("change", renderDeals);
sortSelect.addEventListener("change", renderDeals);
[searchInput, minPriceInput, maxPriceInput].forEach((el) => el.addEventListener("input", renderDeals));

loadDeals();
