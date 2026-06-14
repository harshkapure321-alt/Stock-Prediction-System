/**
 * main.js — AI Stock Prediction System
 * Shared utilities, chart helpers, AJAX polling, and search.
 */

"use strict";

// ─────────────────────────────────────────────
// GLOBAL CHART DEFAULTS
// ─────────────────────────────────────────────

const CHART_COLORS = {
  cyan:   "#00d4ff",
  green:  "#00e676",
  red:    "#ff3d57",
  gold:   "#ffd700",
  purple: "#8b5cf6",
  text:   "#94a3b8",
  grid:   "#1e2d45",
  bg:     "#111827",
};

if (typeof Chart !== "undefined") {
  Chart.defaults.color = CHART_COLORS.text;
  Chart.defaults.borderColor = CHART_COLORS.grid;
  Chart.defaults.font.family = "'JetBrains Mono', monospace";
  Chart.defaults.font.size = 11;
  Chart.defaults.plugins.legend.position = "top";
  Chart.defaults.plugins.tooltip.backgroundColor = "#0d1421";
  Chart.defaults.plugins.tooltip.borderColor = "#2d4a6e";
  Chart.defaults.plugins.tooltip.borderWidth = 1;
  Chart.defaults.plugins.tooltip.titleColor = "#e2e8f0";
  Chart.defaults.plugins.tooltip.bodyColor = "#94a3b8";
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.cornerRadius = 8;
}

// ─────────────────────────────────────────────
// SEARCH
// ─────────────────────────────────────────────

function initSearch() {
  const input = document.getElementById("stockSearch");
  const dropdown = document.getElementById("searchDropdown");
  if (!input || !dropdown) return;

  let timer;

  input.addEventListener("input", () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (!q) { dropdown.classList.remove("show"); return; }

    timer = setTimeout(async () => {
      const data = await apiFetch(`/api/search?q=${encodeURIComponent(q)}`);
      if (!data?.success) return;

      dropdown.innerHTML = data.data.map(s => `
        <div class="search-item" onclick="goToStock('${s.symbol}')">
          <span class="sym">${s.symbol}</span>
          <span class="name">${s.name}</span>
        </div>
      `).join("");
      dropdown.classList.add("show");
    }, 250);
  });

  document.addEventListener("click", e => {
    if (!input.contains(e.target) && !dropdown.contains(e.target)) {
      dropdown.classList.remove("show");
    }
  });

  input.addEventListener("keydown", e => {
    if (e.key === "Enter") {
      const q = input.value.trim().toUpperCase();
      if (q) goToStock(q);
    }
  });
}

function goToStock(symbol) {
  window.location.href = `/stock/${symbol}`;
}

// ─────────────────────────────────────────────
// API FETCH HELPER
// ─────────────────────────────────────────────

async function apiFetch(url, options = {}) {
  try {
    const res = await fetch(url, options);
    return await res.json();
  } catch (err) {
    console.error("API Error:", err);
    return null;
  }
}

// ─────────────────────────────────────────────
// FORMATTING
// ─────────────────────────────────────────────

function formatPrice(val, currency = "") {
  if (val == null || isNaN(val)) return "—";
  const prefix = currency === "INR" ? "₹" : currency === "USD" ? "$" : "";
  return prefix + parseFloat(val).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 4 });
}

function formatVolume(val) {
  if (!val) return "—";
  if (val >= 1e9) return (val / 1e9).toFixed(2) + "B";
  if (val >= 1e6) return (val / 1e6).toFixed(2) + "M";
  if (val >= 1e3) return (val / 1e3).toFixed(1) + "K";
  return val.toLocaleString();
}

function formatMarketCap(val) {
  if (!val) return "—";
  if (val >= 1e12) return "$" + (val / 1e12).toFixed(2) + "T";
  if (val >= 1e9)  return "$" + (val / 1e9).toFixed(2) + "B";
  if (val >= 1e6)  return "$" + (val / 1e6).toFixed(2) + "M";
  return "$" + val.toLocaleString();
}

function formatChange(val, pct) {
  const arrow = val >= 0 ? "▲" : "▼";
  const cls   = val >= 0 ? "change-up" : "change-down";
  return `<span class="${cls}">${arrow} ${Math.abs(val).toFixed(2)} (${Math.abs(pct).toFixed(2)}%)</span>`;
}

function signalBadge(signal) {
  const map = { BUY: "buy", SELL: "sell", HOLD: "hold" };
  const icons = { BUY: "📈", SELL: "📉", HOLD: "⏸" };
  const cls = map[signal] || "hold";
  return `<span class="signal-badge signal-${cls}">${icons[signal] || ""} ${signal}</span>`;
}

// ─────────────────────────────────────────────
// TOAST NOTIFICATIONS
// ─────────────────────────────────────────────

function showToast(message, type = "info") {
  let container = document.querySelector(".toast-container");
  if (!container) {
    container = document.createElement("div");
    container.className = "toast-container";
    document.body.appendChild(container);
  }

  const colors = { info: "#00d4ff", success: "#00e676", error: "#ff3d57", warning: "#ffd700" };
  const toast = document.createElement("div");
  toast.className = "toast-item";
  toast.style.borderLeftColor = colors[type] || colors.info;
  toast.style.borderLeftWidth = "3px";
  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => toast.remove(), 3500);
}

// ─────────────────────────────────────────────
// CHART BUILDERS
// ─────────────────────────────────────────────

function buildLineChart(ctx, labels, prices, label = "Price") {
  return new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [{
        label,
        data: prices,
        borderColor: CHART_COLORS.cyan,
        backgroundColor: (ctx) => {
          const gradient = ctx.chart.ctx.createLinearGradient(0, 0, 0, 300);
          gradient.addColorStop(0, "rgba(0,212,255,0.15)");
          gradient.addColorStop(1, "rgba(0,212,255,0)");
          return gradient;
        },
        borderWidth: 1.5,
        fill: true,
        tension: 0.3,
        pointRadius: 0,
        pointHoverRadius: 4,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      interaction: { intersect: false, mode: "index" },
      plugins: { legend: { display: false } },
      scales: {
        x: {
          grid: { color: CHART_COLORS.grid, drawBorder: false },
          ticks: { maxTicksLimit: 8, maxRotation: 0 }
        },
        y: {
          grid: { color: CHART_COLORS.grid, drawBorder: false },
          ticks: { callback: v => "$" + v.toFixed(2) }
        }
      }
    }
  });
}

function buildCandlestickChart(ctx, ohlcData) {
  // Render as OHLC bars using a bar chart approximation
  const labels   = ohlcData.map(d => new Date(d.time).toLocaleDateString());
  const highs    = ohlcData.map(d => d.high);
  const lows     = ohlcData.map(d => d.low);
  const closes   = ohlcData.map(d => d.close);
  const opens    = ohlcData.map(d => d.open);
  const colors   = closes.map((c, i) => c >= opens[i] ? CHART_COLORS.green : CHART_COLORS.red);

  return new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "High-Low Range",
          data: ohlcData.map(d => [d.low, d.high]),
          backgroundColor: colors.map(c => c + "30"),
          borderColor: colors,
          borderWidth: 1,
          borderSkipped: false,
        },
        {
          label: "Open-Close",
          data: ohlcData.map(d => [
            Math.min(d.open, d.close),
            Math.max(d.open, d.close)
          ]),
          backgroundColor: colors.map(c => c + "aa"),
          borderColor: colors,
          borderWidth: 1,
          borderSkipped: false,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: (ctx) => {
              const i = ctx.dataIndex;
              const d = ohlcData[i];
              return [`O: ${d.open}  H: ${d.high}  L: ${d.low}  C: ${d.close}`];
            }
          }
        }
      },
      scales: {
        x: { grid: { color: CHART_COLORS.grid }, ticks: { maxTicksLimit: 10, maxRotation: 0 } },
        y: { grid: { color: CHART_COLORS.grid }, ticks: { callback: v => "$" + v.toFixed(2) } }
      }
    }
  });
}

function buildVolumeChart(ctx, labels, volumes) {
  return new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [{
        label: "Volume",
        data: volumes,
        backgroundColor: CHART_COLORS.purple + "60",
        borderColor: CHART_COLORS.purple,
        borderWidth: 1,
        borderRadius: 2,
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { color: CHART_COLORS.grid }, ticks: { maxTicksLimit: 8, maxRotation: 0 } },
        y: { grid: { color: CHART_COLORS.grid }, ticks: { callback: v => formatVolume(v) } }
      }
    }
  });
}

function buildPredictionChart(ctx, labels, actual, predicted) {
  return new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Actual",
          data: actual,
          borderColor: CHART_COLORS.cyan,
          borderWidth: 1.5,
          fill: false,
          tension: 0.3,
          pointRadius: 0,
        },
        {
          label: "Predicted",
          data: predicted,
          borderColor: CHART_COLORS.gold,
          borderDash: [5, 3],
          borderWidth: 2,
          fill: false,
          tension: 0.3,
          pointRadius: 3,
          pointBackgroundColor: CHART_COLORS.gold,
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: true,
      interaction: { intersect: false, mode: "index" },
      plugins: {
        legend: {
          labels: { usePointStyle: true, boxWidth: 8, padding: 16 }
        }
      },
      scales: {
        x: { grid: { color: CHART_COLORS.grid }, ticks: { maxTicksLimit: 8, maxRotation: 0 } },
        y: { grid: { color: CHART_COLORS.grid }, ticks: { callback: v => "$" + v.toFixed(2) } }
      }
    }
  });
}

// ─────────────────────────────────────────────
// INIT
// ─────────────────────────────────────────────

document.addEventListener("DOMContentLoaded", () => {
  initSearch();

  // Highlight active nav link
  const path = window.location.pathname;
  document.querySelectorAll(".nav-link").forEach(link => {
    if (link.getAttribute("href") === path) link.classList.add("active");
  });
});
