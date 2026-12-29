const RAW_DEALS_URL =
  "https://raw.githubusercontent.com/bent11282023-creator/Price-Pulse-A-PC-price-tracker/main/data/deals.json";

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

let allDeals = [];
let activeCategory = "all";
let activeCondition = "all";
let activeStore = "all";

const regionSelect = document.getElementById("regionSelect");
const searchInput = document.getElementById("searchInput");
const sortSelect = document.getElementById("sortSelect");
const minPriceInput = document.getElementById("minPrice");
const maxPriceInput = document.getElementById("maxPrice");
const storePillsEl = document.getElementById("storePills");
const dealsList = document.getElementById("dealsList");
const resultsCount = document.getElementById("resultsCount");
const lastUpdatedEl = document.getElementById("lastUpdated");

function formatMoney(amount, region) {
  const cfg = CURRENCY_CONFIG[region] || CURRENCY_CONFIG.US;
  return new Intl.NumberFormat(cfg.locale, {
    style: "currency",
    currency: cfg.currency,
    maximumFractionDigits: cfg.maxDigits
  }).format(amount);
}

function updateStorePills() {
  const region = regionSelect.value;
  const stores = [...new Set(
    allDeals.filter((d) => d.region === region).map((d) => d.store)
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
  updateStorePills();
  renderDeals();
}

function renderDeals() {
  const region = regionSelect.value;
  const query = searchInput.value.trim().toLowerCase();
  const minP = parseFloat(minPriceInput.value);
  const maxP = parseFloat(maxPriceInput.value);
  const sortMode = sortSelect.value;

  let filtered = allDeals.filter((item) => {
    const cond = (item.condition || "new").toLowerCase();
    if (item.region !== region) return false;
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

  resultsCount.textContent = `Showing ${filtered.length} deal${filtered.length === 1 ? "" : "s"} in ${region}`;

  if (filtered.length === 0) {
    dealsList.innerHTML = `<div class="empty-state">No hardware deals match your filters right now. Try switching Store, Condition, or clearing your search!</div>`;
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
            onerror="this.src='https://placehold.co/200x200/faf6f2/382920?text=${encodeURIComponent(deal.store || "PC+Gear")}'"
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

document.getElementById("categoryPills").addEventListener("click", (e) => {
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

sortSelect.addEventListener("change", renderDeals);
[searchInput, minPriceInput, maxPriceInput].forEach((el) => el.addEventListener("input", renderDeals));

loadDeals();
