const ghUser = location.hostname.endsWith(".github.io")
  ? location.hostname.replace(".github.io", "")
  : "PricesPulse";
const ghRepo = location.pathname.split("/").filter(Boolean)[0] || "PricesPulse";
const RAW_DEALS_URL = `https://raw.githubusercontent.com/${ghUser}/${ghRepo}/main/data/deals.json`;

const CURRENCY_CONFIG = {
  VN: { locale: "vi-VN", currency: "VND", maxDigits: 0 },
  SG: { locale: "en-SG", currency: "SGD", maxDigits: 2 },
  MY: { locale: "ms-MY", currency: "MYR", maxDigits: 0 },
  TH: { locale: "th-TH", currency: "THB", maxDigits: 0 },
  PH: { locale: "en-PH", currency: "PHP", maxDigits: 0 },
  ID: { locale: "id-ID", currency: "IDR", maxDigits: 0 },
  US: { locale: "en-US", currency: "USD", maxDigits: 2 },
  CA: { locale: "en-CA", currency: "CAD", maxDigits: 2 },
  EU: { locale: "de-DE", currency: "EUR", maxDigits: 2 },
  UK: { locale: "en-GB", currency: "GBP", maxDigits: 2 },
  PL: { locale: "pl-PL", currency: "PLN", maxDigits: 0 },
  RO: { locale: "ro-RO", currency: "RON", maxDigits: 0 },
  CZ: { locale: "cs-CZ", currency: "CZK", maxDigits: 0 },
  HU: { locale: "hu-HU", currency: "HUF", maxDigits: 0 },
  JP: { locale: "ja-JP", currency: "JPY", maxDigits: 0 },
  KR: { locale: "ko-KR", currency: "KRW", maxDigits: 0 },
  TW: { locale: "zh-TW", currency: "TWD", maxDigits: 0 },
  IN: { locale: "en-IN", currency: "INR", maxDigits: 0 },
  AU: { locale: "en-AU", currency: "AUD", maxDigits: 2 },
  NZ: { locale: "en-NZ", currency: "NZD", maxDigits: 2 },
  AE: { locale: "en-AE", currency: "AED", maxDigits: 0 },
  SA: { locale: "en-SA", currency: "SAR", maxDigits: 0 },
  TR: { locale: "tr-TR", currency: "TRY", maxDigits: 0 },
  BR: { locale: "pt-BR", currency: "BRL", maxDigits: 2 },
  MX: { locale: "es-MX", currency: "MXN", maxDigits: 0 },
  AR: { locale: "es-AR", currency: "ARS", maxDigits: 0 },
  CL: { locale: "es-CL", currency: "CLP", maxDigits: 0 },
  ZA: { locale: "en-ZA", currency: "ZAR", maxDigits: 0 }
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

const STORE_DIRECTORY = {
  VN: [["GearVN", "https://gearvn.com"], ["Tin Học Ngôi Sao", "https://tinhocngoisao.com"], ["MemoryZone", "https://memoryzone.com.vn"], ["Phong Vũ", "https://phongvu.vn"], ["Nguyễn Công PC", "https://nguyencongpc.vn"], ["An Phát", "https://www.anphatpc.com.vn"], ["Phúc Anh", "https://www.phucanh.vn"], ["CellphoneS", "https://cellphones.com.vn"]],
  TH: [["JIB", "https://www.jib.co.th"], ["Advice", "https://www.advice.co.th"], ["iHAVECPU", "https://www.ihavecpu.com"], ["Banana IT", "https://www.bnn.in.th"]],
  ID: [["EnterKomputer", "https://www.enterkomputer.com"], ["Tokopedia", "https://www.tokopedia.com"], ["Agres.id", "https://www.agres.id"], ["Bhinneka", "https://www.bhinneka.com"]],
  PH: [["DataBlitz", "https://ecommerce.datablitz.com.ph"], ["PC Express", "https://pcx.com.ph"], ["DynaQuest PC", "https://dynaquestpc.com"], ["EasyPC", "https://easypc.com.ph"]],
  MY: [["IdealTech", "https://idealtech.com.my"], ["TMT", "https://www.tmt.my"], ["CZone", "https://www.czone.com.my"], ["Lazada MY", "https://www.lazada.com.my"], ["Shopee MY", "https://shopee.com.my"]],
  SG: [["Dynacore", "https://dynacoretech.com"], ["Bizgram", "https://www.bizgram.com"], ["Aftershock PC", "https://www.aftershockpc.com"], ["Lazada SG", "https://www.lazada.sg"], ["Shopee SG", "https://shopee.sg"]],
  US: [["Micro Center", "https://www.microcenter.com"], ["Amazon US", "https://www.amazon.com"], ["Newegg", "https://www.newegg.com"], ["Best Buy", "https://www.bestbuy.com"], ["B&H Photo", "https://www.bhphotovideo.com"], ["eBay", "https://www.ebay.com"]],
  CA: [["Canada Computers", "https://www.canadacomputers.com"], ["Memory Express", "https://www.memoryexpress.com"], ["Newegg CA", "https://www.newegg.ca"], ["Amazon CA", "https://www.amazon.ca"], ["Best Buy CA", "https://www.bestbuy.ca"]],
  EU: [["Mindfactory", "https://www.mindfactory.de"], ["Alternate", "https://www.alternate.de"], ["Caseking", "https://www.caseking.de"], ["Computeruniverse", "https://www.computeruniverse.net"], ["Notebooksbilliger", "https://www.notebooksbilliger.de"], ["Amazon.de", "https://www.amazon.de"], ["LDLC", "https://www.ldlc.com"], ["Megekko", "https://www.megekko.nl"], ["Azerty", "https://azerty.nl"], ["PcComponentes", "https://www.pccomponentes.com"], ["BPM Power", "https://www.bpm-power.com"], ["Digitec.ch", "https://www.digitec.ch"], ["Geizhals.de", "https://geizhals.de"]],
  UK: [["Scan UK", "https://www.scan.co.uk"], ["Overclockers UK", "https://www.overclockers.co.uk"], ["CCL Computers", "https://www.cclonline.com"], ["Ebuyer", "https://www.ebuyer.com"], ["Currys", "https://www.currys.co.uk"], ["Amazon UK", "https://www.amazon.co.uk"]],
  PL: [["Morele.net", "https://www.morele.net"], ["x-kom", "https://www.x-kom.pl"], ["Komputronik", "https://www.komputronik.pl"]],
  CZ: [["Alza.cz", "https://www.alza.cz"], ["CZC.cz", "https://www.czc.cz"]],
  RO: [["PC Garage", "https://www.pcgarage.ro"], ["eMAG", "https://www.emag.ro"]],
  HU: [["iPon", "https://ipon.hu"], ["Alza.hu", "https://www.alza.hu"]],
  JP: [["Tsukumo", "https://shop.tsukumo.co.jp"], ["Dospara", "https://www.dospara.co.jp"], ["Ark PC", "https://www.ark-pc.co.jp"], ["Sofmap", "https://www.sofmap.com"], ["Bic Camera", "https://www.biccamera.com"], ["Yodobashi", "https://www.yodobashi.com"], ["Amazon.co.jp", "https://www.amazon.co.jp"], ["Kakaku.com", "https://kakaku.com"]],
  KR: [["Compuzone", "https://www.compuzone.co.kr"], ["Danawa", "https://www.danawa.com"], ["Gmarket", "https://www.gmarket.co.kr"], ["Coupang", "https://www.coupang.com"]],
  TW: [["CoolPC (原價屋)", "https://www.coolpc.com.tw/evaluate.php"], ["PChome 24h", "https://24h.pchome.com.tw"], ["Momo Shop", "https://www.momoshop.com.tw"]],
  IN: [["MDComputers", "https://mdcomputers.in"], ["Vedant Computers", "https://www.vedantcomputers.com"], ["PrimeABGB", "https://www.primeabgb.com"], ["EliteHubs", "https://elitehubs.com"], ["SCL Gaming", "https://sclgaming.in"], ["Amazon India", "https://www.amazon.in"], ["Flipkart", "https://www.flipkart.com"], ["PCPriceTracker.in", "https://pcpricetracker.in"]],
  AU: [["PC Case Gear", "https://www.pccasegear.com"], ["Scorptec", "https://www.scorptec.com.au"], ["Umart", "https://www.umart.com.au"], ["Mwave", "https://www.mwave.com.au"], ["Centre Com", "https://www.centrecom.com.au"], ["PLE Computers", "https://www.ple.com.au"]],
  NZ: [["PB Tech", "https://www.pbtech.co.nz"], ["Computer Lounge", "https://www.computerlounge.co.nz"], ["Mighty Ape", "https://www.mightyape.co.nz"]],
  AE: [["Microless", "https://uae.microless.com"], ["GCC Gamers", "https://gccgamers.com"], ["Gear-Up.me", "https://gear-up.me"], ["Amazon.ae", "https://www.amazon.ae"], ["Noon", "https://www.noon.com"], ["Newegg Global", "https://www.newegg.com/global/ae-en/"]],
  SA: [["Amazon.sa", "https://www.amazon.sa"], ["Newegg Global", "https://www.newegg.com/global/sa-en/"], ["Microless", "https://ksa.microless.com"], ["GCC Gamers", "https://gccgamers.com"]],
  TR: [["İtopya", "https://www.itopya.com"], ["Sinerji", "https://www.sinerji.gen.tr"], ["İncehesap", "https://www.incehesap.com"], ["Gaming.gen.tr", "https://www.gaming.gen.tr"], ["Vatan Bilgisayar", "https://www.vatanbilgisayar.com"], ["Akakçe", "https://www.akakce.com"]],
  BR: [["KaBuM!", "https://www.kabum.com.br"], ["TerabyteShop", "https://www.terabyteshop.com.br"], ["Pichau", "https://www.pichau.com.br"], ["Amazon Brazil", "https://www.amazon.com.br"]],
  MX: [["Cyberpuerta", "https://www.cyberpuerta.mx"], ["DD Tech", "https://ddtech.mx"], ["Digitalife", "https://www.digitalife.com.mx"], ["Amazon Mexico", "https://www.amazon.com.mx"], ["Mercado Libre", "https://www.mercadolibre.com.mx"]],
  AR: [["CompraGamer", "https://compragamer.com"], ["Maximus Gaming", "https://www.maximus.com.ar"], ["Venex", "https://www.venex.com.ar"], ["Mercado Libre", "https://www.mercadolibre.com.ar"]],
  CL: [["SoloTodo", "https://www.solotodo.cl"], ["PC Factory", "https://www.pcfactory.cl"], ["SP Digital", "https://www.spdigital.cl"]],
  ZA: [["Wootware", "https://www.wootware.co.za"], ["Evetech", "https://www.evetech.co.za"], ["Dreamware Tech", "https://www.dreamwaretech.co.za"], ["Rebel Tech", "https://www.rebeltech.co.za"], ["Takealot", "https://www.takealot.com"]]
};

let allDeals = [];
let activeMode = "pc";
let activeCategory = "all";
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
    /\bserver\b/, /\bworkstation\b/, /\bthinkcentre\b/, /\bthinkpad\b/, /\bideapad\b/,
    /\bomnibook\b/, /\bomen\b/, /\blegion 5\b/, /\bswift go\b/, /\bacemagic\b/,
    /\bbeelink\b/, /\bminisforum\b/, /\bmac mini\b/, /\bhandheld\b/, /\bmsi claw\b/,
    /\bwindows 11\b/, /\bwin 11\b/, /\biphone\b/, /\bfootball manager\b/
  ];
  if (patterns.some((rx) => rx.test(text))) return true;
  if (/\b\d+gb\b.*(ram|ddr)/.test(text) && /\b(256gb|512gb|1tb|2tb)\b.*ssd/.test(text)) return true;
  return false;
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
    : "Search RTX 5070, OLED, Ryzen, Mindfactory, GearVN...";

  if (prebuiltWrap) prebuiltWrap.style.display = isMobile ? "none" : "inline-flex";

  const cats = MODE_CATEGORIES[activeMode];
  categoryPillsEl.innerHTML = cats.map(([val, label]) =>
    `<button class="pill ${activeCategory === val ? "active" : ""}" data-cat="${val}">${label}</button>`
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
    const dir = STORE_DIRECTORY[region] || [];
    resultsCount.textContent = `0 live auto-scraped ${activeMode === "mobile" ? "mobile/laptop" : "PC"} deals in ${region}`;
    const linksHtml = dir.map(([name, url]) =>
      `<a class="buy-btn" style="width:auto;margin:6px;" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(name)} ↗</a>`
    ).join("");
    dealsList.innerHTML = `
      <div class="empty-state">
        <p style="margin-bottom:14px;color:var(--text-main);font-weight:600;">
          No live ${activeMode === "mobile" ? "handheld, laptop, or phone" : "PC & monitor"} deals scraped for ${escapeHtml(region)} yet.
        </p>
        <p style="margin-bottom:16px;">Jump straight to the top local tech stores in ${escapeHtml(region)}:</p>
        <div style="display:flex;flex-wrap:wrap;justify-content:center;">${linksHtml}</div>
      </div>`;
    return;
  }

  let filtered = modeDeals.filter((item) => {
    const cond = (item.condition || "new").toLowerCase();
    if (hidePrebuilts && isPrebuiltOrSystem(item)) return false;
    if (activeCategory !== "all" && item.category !== activeCategory) return false;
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
    dealsList.innerHTML = `<div class="empty-state">No deals match your filters right now. Try switching Store, Condition, or clearing your search!</div>`;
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
