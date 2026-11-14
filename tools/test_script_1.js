
// ==================== IBO-TS REAL BACKEND QUANTITATIVE PERFORMANCE ENGINE ====================
let chartInstances = {};
let fullDailyData = [];
let currentDailyPage = 0;
const pageSize = 50;
let currentTimeframe = '30d';

// Shamsi date formatter using standard Intl
function getShamsiDateStr(daysAgo) {
  const d = new Date();
  d.setDate(d.getDate() - daysAgo);
  try {
    return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
      year: 'numeric',
      month: 'long',
      day: 'numeric'
    }).format(d);
  } catch (e) {
    return d.toLocaleDateString('en-US');
  }
}

// Shamsi date formatter directly from calendar date string (YYYY-MM-DD)
function formatShamsiDate(dateStr) {
  if (!dateStr) return '';
  try {
    const raw = dateStr.split(' ')[0];
    const parts = raw.split('-');
    if (parts.length === 3) {
      const d = new Date(parseInt(parts[0], 10), parseInt(parts[1], 10) - 1, parseInt(parts[2], 10));
      return new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
      }).format(d);
    }
  } catch (e) {}
  return dateStr;
}

function getDayTitle(daysAgo) {
  if (daysAgo === 0) return 'امروز';
  if (daysAgo === 1) return 'دیروز';
  if (daysAgo === 2) return 'پریروز';
  return `${daysAgo} روز پیش`;
}

// Render Daily Table with Strict English Digits
function renderDailyTable() {
  const tbody = document.getElementById('dailyTableBody');
  if (!tbody) return;
  const start = currentDailyPage * pageSize;
  const end = Math.min(start + pageSize, fullDailyData.length);
  const pageItems = fullDailyData.slice(start, end);

  if (pageItems.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="4" style="text-align:center; padding:1.5rem; color:var(--text-muted); font-weight:700;">
          در بازه زمانی انتخاب‌شده معامله بسته‌شده‌ای ثبت نشده است.
        </td>
      </tr>
    `;
  } else {
    tbody.innerHTML = pageItems.map(item => {
      const isProfit = item.pnlPct >= 0;
      const pnlSign = isProfit ? '+' : '';
      const pnlColor = isProfit ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';
      const statusBadge = isProfit
        ? '<span class="badge-status-profit"><i class="bi bi-check-circle-fill"></i> سودآور</span>'
        : '<span class="badge-status-loss"><i class="bi bi-shield-x"></i> حد ضرر</span>';

      return `
        <tr>
          <td>
            <div style="font-weight:900; color:var(--text-heading); font-size:0.95rem;">${item.dayTitle}</div>
            <div style="font-size:0.78rem; color:var(--text-muted); font-weight:600;">${item.dateShamsi}</div>
          </td>

          <td style="text-align:left;">
            <span class="mono" style="color:${pnlColor}; font-size:1.05rem; font-weight:900 !important;">${pnlSign}${item.pnlPct.toFixed(2)}%</span>
          </td>
          <td style="text-align:center;">
            ${statusBadge}
          </td>
          <td style="text-align:center;">
            <div style="display:inline-flex; gap:0.4rem; align-items:center; justify-content:center;">
              <button type="button" class="btn btn-sm btn-outline" style="border-radius:10px; font-size:0.78rem; padding:0.35rem 0.65rem; font-weight:700; color:var(--brand-indigo); border-color:var(--brand-indigo);" onclick="openDailyReportModal('${item.date}', '${item.dayTitle}', ${item.pnlPct}, ${item.pnlUsdt}, ${item.tradesCount}, ${item.posCount}, ${item.negCount}, ${item.posPnlPct}, ${item.negPnlPct}, ${item.maxDD})">
                خلاصه <i class="bi bi-eye"></i>
              </button>
              <a class="btn btn-sm btn-outline" style="border-radius:10px; font-size:0.78rem; padding:0.35rem 0.65rem; font-weight:700; color:var(--text-muted); border-color:var(--border-light); text-decoration:none;" href="/performance/journal-article?date=${encodeURIComponent(item.date || '')}" target="_blank" title="مشاهده ژورنال روزنامه‌ای">
                ژورنال <i class="bi bi-newspaper"></i>
              </a>
            </div>
          </td>
        </tr>
      `;
    }).join('');
  }

  const pStart = document.getElementById('pagStart');
  const pEnd = document.getElementById('pagEnd');
  const pTotal = document.getElementById('pagTotal');
  if (pStart) pStart.textContent = fullDailyData.length > 0 ? start + 1 : 0;
  if (pEnd) pEnd.textContent = end;
  if (pTotal) pTotal.textContent = fullDailyData.length;

  const btnPrev = document.getElementById('btnPrevPage');
  const btnNext = document.getElementById('btnNextPage');
  if (btnPrev) btnPrev.disabled = currentDailyPage === 0;
  if (btnNext) btnNext.disabled = end >= fullDailyData.length;
}

function changeDailyPage(dir) {
  const maxPages = Math.max(1, Math.ceil(fullDailyData.length / pageSize));
  currentDailyPage = Math.max(0, Math.min(maxPages - 1, currentDailyPage + dir));
  renderDailyTable();
}

function renderClosedTradesTable(historyRows) {
  const tbody = document.querySelector('#tradesTable tbody');
  const emptyBox = document.getElementById('pnlEmpty');
  const escapeHtml = (value) => String(value ?? '').replace(/[&<>'"]/g, char => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
  })[char]);
  if (!tbody) return;
  const rows = Array.isArray(historyRows) ? historyRows.filter(r => String(r.status || '').toUpperCase() !== 'OPEN') : [];
  if (rows.length === 0) {
    tbody.innerHTML = '';
    if (emptyBox) emptyBox.style.display = 'block';
    return;
  }
  if (emptyBox) emptyBox.style.display = 'none';
  tbody.innerHTML = rows.slice(0, 60).map(r => {
    const pnl = Number(r.pnl_pct || 0);
    const isPos = pnl >= 0;
    const pnlColor = isPos ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';
    const dirTag = (String(r.direction || '').toUpperCase() === 'SELL') ? 'SELL' : 'BUY';
    r.timeframe = escapeHtml(r.timeframe || '');
    const tfTag = r.timeframe ? ` · ${r.timeframe}` : '';
    const timeStr = (r.exit_time || r.entry_time || r.time || '').slice(0, 16).replace('T', ' ');
    return `
      <tr>
        <td style="padding:.6rem .75rem; border-bottom:1px solid var(--border-light); font-weight:800;">
          <span class="mono">${escapeHtml(r.symbol || '--')}</span>
          <span class="mono" style="font-size:.72rem; color:var(--text-muted); margin-right:.35rem;">${dirTag}${tfTag}</span>
        </td>
        <td style="padding:.6rem .75rem; border-bottom:1px solid var(--border-light);">
          <span style="font-weight:700; color:${pnlColor};">${escapeHtml(r.outcome || r.status || '--')}</span>
          <span class="mono" style="display:block; font-size:.72rem; color:var(--text-muted);">${escapeHtml(timeStr)}</span>
        </td>
        <td style="text-align:left; padding:.6rem .75rem; border-bottom:1px solid var(--border-light);">
          <span class="mono" style="font-weight:900; color:${pnlColor};">${isPos ? '+' : ''}${pnl.toFixed(2)}%</span>
        </td>
      </tr>
    `;
  }).join('');
}

// ==================== 24-HOUR REPORT MODAL LOGIC ====================
async function openDailyReportModal(dateStr, dayTitle, pnlPct, pnlUsdt, tradesCount, posCount, negCount, posPnl, negPnl, maxDD) {
  const modal = document.getElementById('dailyReportModal');
  if (!modal) return;

  // Set header & basic values
  document.getElementById('modalReportTitle').textContent = `ژورنال و گزارش تحلیلی دوره 24 ساعته (${dayTitle || dateStr})`;
  document.getElementById('modalReportSubtitle').textContent = `تاریخ دوره: ${dateStr || '--'} | انطباق الگوریتمی و استنتاج کوانتومی`;

  const btnStandalone = document.getElementById('btnOpenStandaloneArticle');
  if (btnStandalone) {
    btnStandalone.href = `/performance/journal-article?date=${encodeURIComponent(dateStr)}`;
  }

  const elPnlPct = document.getElementById('modalPnlPct');
  elPnlPct.textContent = (pnlPct >= 0 ? '+' : '') + Number(pnlPct).toFixed(2) + '%';
  elPnlPct.style.color = pnlPct >= 0 ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';

  const elPnlUsdt = document.getElementById('modalPnlUsdt');
  elPnlUsdt.textContent = (pnlUsdt >= 0 ? '+' : '') + Number(pnlUsdt).toFixed(2) + ' USDT';
  elPnlUsdt.style.color = pnlUsdt >= 0 ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';

  document.getElementById('modalTradesCount').textContent = Number(tradesCount).toLocaleString('en-US');
  document.getElementById('modalPosCount').textContent = Number(posCount).toLocaleString('en-US');
  document.getElementById('modalMaxDD').textContent = Number(maxDD).toFixed(2) + '%';

  document.getElementById('modalGenStatus').textContent = 'در حال ارتباط با موتور گزارش‌گیری...';
  document.getElementById('modalModelBadge').textContent = 'Engine: Querying...';

  // Open modal
  modal.style.display = 'block';
  document.body.style.overflow = 'hidden';

  // Fetch report from backend
  try {
    const res = await fetch(`/api/v1/signals/performance/daily-report?date=${encodeURIComponent(dateStr)}`);
    if (!res.ok) throw new Error('Network error fetching daily report');
    const data = await res.json();
    if (data.status === 'ok' && data.report) {
      const rep = data.report;
      const sec = rep.sections || {};

      document.getElementById('secA').textContent = sec.A_executive_summary || '--';
      document.getElementById('secB').textContent = sec.B_numerical_performance || '--';
      document.getElementById('secC').textContent = sec.C_positive_negative_results || '--';
      document.getElementById('secD').textContent = sec.D_detailed_journal || '--';
      document.getElementById('secE').textContent = sec.E_daily_status_history || '--';
      document.getElementById('secF').textContent = sec.F_analytical_commentary || '--';
      document.getElementById('secG').textContent = sec.G_data_quality || '--';
      document.getElementById('secH').textContent = sec.H_final_summary || '--';

      if (rep.encyclopedic_essay) {
        document.getElementById('secEssay').textContent = rep.encyclopedic_essay;
      }

      const st = rep.ai_generation_status;
      if (st === 'SUCCESS') {
        document.getElementById('modalGenStatus').textContent = 'تولید هوش مصنوعی تایید شده (Gemini)';
        document.getElementById('modalGenStatus').style.color = 'var(--profit-emerald)';
        document.getElementById('modalModelBadge').textContent = `Model: ${rep.model_used || 'Gemini'}`;
      } else {
        document.getElementById('modalGenStatus').textContent = 'گزارش قطعی راستی‌آزمایی‌شده (Ground Truth)';
        document.getElementById('modalGenStatus').style.color = 'var(--brand-indigo)';
        document.getElementById('modalModelBadge').textContent = 'Engine: Deterministic Engine';
      }
    } else {
      document.getElementById('modalGenStatus').textContent = 'پاسخ پیش‌فرض محاسباتی';
    }
  } catch (err) {
    document.getElementById('modalGenStatus').textContent = 'خطا در ارتباط با سرور';
    document.getElementById('modalModelBadge').textContent = 'Engine: Offline Fallback';
  }
}

function closeDailyReportModal() {
  const modal = document.getElementById('dailyReportModal');
  if (modal) {
    modal.style.display = 'none';
    document.body.style.overflow = '';
  }
}

// Close on backdrop click
window.addEventListener('click', (e) => {
  const modal = document.getElementById('dailyReportModal');
  if (modal && e.target === modal) {
    closeDailyReportModal();
  }
});

// Close on Escape key
window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') {
    closeDailyReportModal();
  }
});

// ==================== INITIALIZE 8 QUANTITATIVE CHARTS WITH REAL DATA ====================
function formatChartTick(v, withPlus = false) {
  if (v == null || isNaN(v)) return '0%';
  const num = Number(v);
  const rounded = Math.round(num * 1000) / 1000;
  const sign = rounded > 0 && withPlus ? '+' : (rounded < 0 ? '-' : '');
  const absVal = Math.abs(rounded);
  const strVal = absVal >= 100
    ? Math.round(absVal).toLocaleString('en-US')
    : absVal.toFixed(2).replace(/\.?0+$/, '');
  return `\u200E${sign}${strVal}%`;
}

let lastPerfData = null;
let perfRequestSeq = 0;
let perfAbortController = null;

function mapDailyTableItems(dailyList) {
  if (!Array.isArray(dailyList) || dailyList.length === 0) return [];
  return dailyList.map((item) => ({
    dayIndex: item.day_index,
    dayTitle: item.day_title,
    date: item.date,
    dateShamsi: item.day_title === '1 ساعت اخیر' ? item.date : formatShamsiDate(item.date),
    pnlPct: item.pnl_pct,
    pnlUsdt: item.pnl_usdt,
    tradesCount: item.trades_count || 0,
    posCount: item.pos_count || 0,
    negCount: item.neg_count || 0,
    posPnlPct: item.pos_pnl_pct || 0,
    negPnlPct: item.neg_pnl_pct || 0,
    maxDD: item.max_dd,
    status: item.status
  }));
}

function applyPerfMetricsUI(perfData) {
  const m = (perfData && perfData.metrics) ? perfData.metrics : {};
  const elWinrate = document.getElementById('kpiWinrate');
  const elTrades = document.getElementById('kpiTrades');
  const elCum = document.getElementById('kpiCum');
  const elPF = document.getElementById('kpiPF');
  const elMaxDD = document.getElementById('kpiMaxDD');
  const elMaxDDRel = document.getElementById('kpiMaxDDRel');
  const elSharpe = document.getElementById('kpiSharpe');

  if (elWinrate) {
    elWinrate.textContent = m.win_rate_pct != null ? Number(m.win_rate_pct).toFixed(1) + '%' : '—';
    elWinrate.style.fontWeight = '900';
  }
  if (elTrades) {
    elTrades.textContent = m.total_trades != null ? Number(m.total_trades).toLocaleString('en-US') : '0';
    elTrades.style.fontWeight = '900';
  }
  if (elCum) {
    const cumPnl = m.cumulative_pnl_pct != null ? Number(m.cumulative_pnl_pct) : 0.0;
    elCum.textContent = (cumPnl >= 0 ? '+' : '') + cumPnl.toFixed(1) + '%';
    elCum.style.color = cumPnl >= 0 ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';
    elCum.style.fontWeight = '900';
  }
  if (elPF) {
    elPF.textContent = m.profit_factor != null ? Number(m.profit_factor).toFixed(2) : '0.00';
    elPF.style.fontWeight = '900';
  }
  if (elMaxDD) {
    const maxDD = m.max_drawdown_pct != null ? Number(m.max_drawdown_pct) : 0.0;
    elMaxDD.textContent = (maxDD === 0 ? '0.0' : '-' + Math.abs(maxDD).toFixed(1)) + '%';
    elMaxDD.style.fontWeight = '900';
  }
  if (elMaxDDRel) {
    const maxDD = m.max_drawdown_pct != null ? Math.abs(Number(m.max_drawdown_pct)) : 0.0;
    const relDD = m.max_drawdown_rel_pct != null ? Math.abs(Number(m.max_drawdown_rel_pct)) : null;
    elMaxDDRel.textContent = (relDD != null && maxDD > 100) ? `(-${relDD.toFixed(1)}% سرمایه)` : '';
  }
  if (elSharpe) {
    elSharpe.textContent = m.sharpe_ratio != null ? Number(m.sharpe_ratio).toFixed(2) : '0.00';
    elSharpe.style.fontWeight = '900';
  }
}

function renderAllCharts(perfData) {
  if (typeof Chart === 'undefined') {
    setTimeout(() => renderAllCharts(perfData), 150);
    return;
  }

  const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
  const textColor = isDark ? '#94A3B8' : '#475569';
  const gridColor = isDark ? 'rgba(255, 255, 255, 0.09)' : 'rgba(100, 116, 139, 0.28)';
  const borderColor = isDark ? 'rgba(255, 255, 255, 0.18)' : 'rgba(100, 116, 139, 0.40)';

  Chart.defaults.color = textColor;
  Chart.defaults.font.family = "'JetBrains Mono', 'Vazirmatn', sans-serif";

  ['chartEquity', 'chartBarPnL', 'chartWinLoss', 'chartDrawdown', 'chartExchanges', 'chartRadar', 'chartMargin', 'chartDuration'].forEach(id => {
    if (chartInstances[id]) {
      try { chartInstances[id].destroy(); } catch(e) {}
      delete chartInstances[id];
    }
  });

  const eqCurve = Array.isArray(perfData.equity_curve) ? perfData.equity_curve : [];
  const metrics = perfData.metrics || {};
  const donut = perfData.donut_chart || {};
  const totalTrades = Number(metrics.total_trades || 0);

  // Update 8 Dynamic Chart Badges (strictly from backend data)
  const badgeEq = document.getElementById('badgeChartEquity');
  const badgeTr = document.getElementById('badgeChartTrades');
  const badgeWL = document.getElementById('badgeChartWinLoss');
  const badgeDD = document.getElementById('badgeChartDrawdown');
  const badgeEx = document.getElementById('badgeChartExchanges');
  const badgeRad = document.getElementById('badgeChartRadar');
  const badgeMar = document.getElementById('badgeChartMargin');
  const badgeDur = document.getElementById('badgeChartDuration');

  if (badgeEq) {
    const cum = metrics.cumulative_pnl_pct != null ? Number(metrics.cumulative_pnl_pct) : 0.0;
    badgeEq.textContent = (cum >= 0 ? '+' : '') + cum.toFixed(1) + '%';
    badgeEq.style.color = cum >= 0 ? 'var(--profit-emerald)' : 'var(--risk-red, #EF4444)';
  }
  if (badgeTr) {
    badgeTr.textContent = totalTrades.toLocaleString('en-US') + ' Trades';
  }
  if (badgeWL) {
    badgeWL.textContent = (metrics.win_rate_pct != null ? Number(metrics.win_rate_pct).toFixed(1) : '0.0') + '% Win';
  }
  if (badgeDD) {
    const dd = metrics.max_drawdown_pct != null ? Number(metrics.max_drawdown_pct) : 0.0;
    badgeDD.textContent = (dd === 0 ? '0.0' : '-' + Math.abs(dd).toFixed(1)) + '% Max';
  }
  if (badgeEx) {
    const tfBr = perfData.timeframe_breakdown || {};
    const activeCount = Array.isArray(tfBr.counts) ? tfBr.counts.filter(c => Number(c) > 0).length : 0;
    badgeEx.textContent = activeCount > 0 ? `${activeCount} TF Groups` : '0 Trades';
  }
  if (badgeRad) {
    const cScore = perfData.composite_score != null ? perfData.composite_score : 0;
    badgeRad.textContent = 'Score: ' + cScore + '/100';
  }
  if (badgeMar) {
    const md = Array.isArray(perfData.margin_distribution) ? perfData.margin_distribution : [];
    const saPct = md.length >= 4 ? (Number(md[0] || 0) + Number(md[3] || 0)) : 0;
    badgeMar.textContent = totalTrades > 0 ? `S+A: ${saPct}%` : 'S / A / B / C';
  }
  if (badgeDur) {
    const avgDur = perfData.avg_duration_h != null ? Number(perfData.avg_duration_h) : 0.0;
    badgeDur.textContent = 'Avg: ' + avgDur + 'h';
  }

  // 1. Equity Curve Chart
  const ctxEq = document.getElementById('chartEquity');
  if (ctxEq) {
    let labels = eqCurve.map(pt => pt.symbol ? pt.symbol.replace('USDT', '') : '#' + (pt.trade_index || ''));
    let dataPts = eqCurve.map(pt => Number(pt.cumulative_equity || 0));
    if (labels.length === 1) {
      labels = ['Start', labels[0]];
      dataPts = [0, dataPts[0]];
    } else if (labels.length === 0) {
      labels = ['بدون معامله'];
      dataPts = [0];
    }
    const lastEq = dataPts.length ? dataPts[dataPts.length - 1] : 0;
    const isProf = lastEq >= 0;

    chartInstances['chartEquity'] = new Chart(ctxEq, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [{
          label: 'بازده تجمعی',
          data: dataPts,
          borderColor: isProf ? '#10B981' : '#EF4444',
          backgroundColor: isProf ? 'rgba(16, 185, 129, 0.12)' : 'rgba(239, 68, 68, 0.12)',
          fill: true,
          tension: 0.35,
          borderWidth: 3,
          pointRadius: dataPts.length > 35 ? 1.5 : 3,
          pointHoverRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => ` Equity: ${ctx.parsed.y >= 0 ? '+' : ''}${ctx.parsed.y.toFixed(2)}%`
            }
          }
        },
        scales: {
          x: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { maxRotation: 45, minRotation: 0, autoSkip: true, maxTicksLimit: 12, color: textColor }
          },
          y: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { callback: v => formatChartTick(v, true), color: textColor }
          }
        }
      }
    });
  }

  // 2. Periodic PnL (Recent Individual Trades Bar Chart)
  const ctxBar = document.getElementById('chartBarPnL');
  if (ctxBar) {
    const hist = perfData.histogram_chart || {};
    let barLabels = Array.isArray(hist.labels) && hist.labels.length ? hist.labels.slice(-30) : [];
    let barValues = Array.isArray(hist.values) && hist.values.length ? hist.values.slice(-30) : [];
    if (barLabels.length === 0) {
      barLabels = ['بدون معامله'];
      barValues = [0];
    }
    const bgColors = barValues.map(v => v > 0 ? '#10B981' : (v < 0 ? '#EF4444' : '#94A3B8'));

    chartInstances['chartBarPnL'] = new Chart(ctxBar, {
      type: 'bar',
      data: {
        labels: barLabels,
        datasets: [{
          label: 'سود و زیان',
          data: barValues,
          backgroundColor: bgColors,
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => ` PnL: ${ctx.parsed.y >= 0 ? '+' : ''}${ctx.parsed.y.toFixed(2)}%`
            }
          }
        },
        scales: {
          x: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { maxRotation: 45, autoSkip: true, maxTicksLimit: 15, color: textColor }
          },
          y: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { callback: v => formatChartTick(v, true), color: textColor }
          }
        }
      }
    });
  }

  // 3. Win / Loss Distribution Donut
  const ctxWL = document.getElementById('chartWinLoss');
  if (ctxWL) {
    const rawDonut = Array.isArray(donut.data) && donut.data.length >= 2
      ? donut.data.map(v => Number(v) || 0)
      : [Number(metrics.tp_hits || 0), Number(metrics.sl_hits || 0), Number(metrics.open_signals || 0)];
    const hasAny = rawDonut.some(v => v > 0);
    chartInstances['chartWinLoss'] = new Chart(ctxWL, {
      type: 'doughnut',
      data: {
        labels: hasAny ? ['سودده', 'حد ضرر', 'در جریان'] : ['بدون معامله در بازه'],
        datasets: [{
          data: hasAny ? rawDonut : [1],
          backgroundColor: hasAny ? ['#10B981', '#EF4444', '#3B82F6'] : ['rgba(148, 163, 184, 0.25)'],
          borderWidth: 0,
          hoverOffset: hasAny ? 6 : 0
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            position: 'bottom',
            labels: { boxWidth: 12, padding: 14, font: { weight: '800' }, color: textColor }
          }
        },
        cutout: '68%'
      }
    });
  }

  // 4. Drawdown Risk Curve
  const ctxDD = document.getElementById('chartDrawdown');
  if (ctxDD) {
    const ddChart = perfData.drawdown_chart || {};
    let ddLabels = Array.isArray(ddChart.labels) && ddChart.labels.length ? ddChart.labels : [];
    let ddValues = Array.isArray(ddChart.drawdown_pct) && ddChart.drawdown_pct.length ? ddChart.drawdown_pct : [];
    if (ddLabels.length === 1) {
      ddLabels = ['Start', ddLabels[0]];
      ddValues = [0, ddValues[0]];
    } else if (ddLabels.length === 0) {
      ddLabels = ['بدون معامله'];
      ddValues = [0];
    }

    chartInstances['chartDrawdown'] = new Chart(ctxDD, {
      type: 'line',
      data: {
        labels: ddLabels,
        datasets: [{
          label: 'میزان افت',
          data: ddValues,
          borderColor: '#EF4444',
          backgroundColor: 'rgba(239, 68, 68, 0.14)',
          fill: true,
          tension: 0.35,
          borderWidth: 2.5,
          pointRadius: ddValues.length > 35 ? 1.5 : 2.5
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => ` Drawdown: ${formatChartTick(ctx.parsed.y, false)}`
            }
          }
        },
        scales: {
          x: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { maxRotation: 45, autoSkip: true, maxTicksLimit: 12, color: textColor }
          },
          y: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { callback: v => formatChartTick(v, false), color: textColor }
          }
        }
      }
    });
  }

  // 5. Real Timeframe-Group Breakdown Bar (reuses #chartExchanges canvas)
  const ctxEx = document.getElementById('chartExchanges');
  if (ctxEx) {
    const tfBr = perfData.timeframe_breakdown || {};
    const exLabels = Array.isArray(tfBr.labels) && tfBr.labels.length ? tfBr.labels : ['1m-5m', '15m-30m', '1h-2h', '4h-12h', '1d', 'Multi-TF'];
    const exData = Array.isArray(tfBr.win_rates) && tfBr.win_rates.length === exLabels.length
      ? tfBr.win_rates.map(v => Number(v) || 0)
      : exLabels.map(() => 0);
    const exCounts = Array.isArray(tfBr.counts) ? tfBr.counts : [];
    const exPnls = Array.isArray(tfBr.pnls) ? tfBr.pnls : [];
    chartInstances['chartExchanges'] = new Chart(ctxEx, {
      type: 'bar',
      data: {
        labels: exLabels,
        datasets: [{
          label: 'نرخ برد',
          data: exData,
          backgroundColor: ['#F59E0B', '#3B82F6', '#06B6D4', '#8B5CF6', '#10B981', '#EC4899'],
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: ctx => {
                const i = ctx.dataIndex;
                const cnt = exCounts[i] != null ? ` | ${Number(exCounts[i]).toLocaleString('en-US')} ترید` : '';
                const pnl = exPnls[i] != null ? ` | ${Number(exPnls[i]) >= 0 ? '+' : ''}${Number(exPnls[i]).toFixed(1)}%` : '';
                return ` WR: ${Number(ctx.parsed.y || 0).toFixed(1)}%${cnt}${pnl}`;
              }
            }
          }
        },
        scales: {
          x: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { maxRotation: 0, minRotation: 0, autoSkip: false, font: { size: 10, weight: '800' }, color: textColor }
          },
          y: {
            min: 0,
            max: 100,
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { callback: v => formatChartTick(v, false), color: textColor }
          }
        }
      }
    });
  }

  // 6. Quantitative Risk Radar
  const ctxRadar = document.getElementById('chartRadar');
  if (ctxRadar) {
    const radarData = Array.isArray(perfData.radar_scores) && perfData.radar_scores.length === 6
      ? perfData.radar_scores
      : [0, 0, 0, 0, 0, 0];
    chartInstances['chartRadar'] = new Chart(ctxRadar, {
      type: 'radar',
      data: {
        labels: ['ثبات', 'سودآوری', 'کنترل افت', 'پایداری', 'شارپ', 'بهبودی'],
        datasets: [{
          label: 'Quantitative Score',
          data: radarData,
          borderColor: '#06B6D4',
          backgroundColor: 'rgba(6, 182, 212, 0.22)',
          pointBackgroundColor: '#06B6D4',
          borderWidth: 2.5,
          pointRadius: 3
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          r: {
            angleLines: { color: gridColor },
            grid: { color: gridColor },
            pointLabels: { color: textColor, font: { weight: '700', size: 11 } },
            suggestedMin: 0,
            suggestedMax: 100,
            ticks: { display: false }
          }
        }
      }
    });
  }

  // 7. Margin Allocation Doughnut
  const ctxMargin = document.getElementById('chartMargin');
  if (ctxMargin) {
    const rawMargin = Array.isArray(perfData.margin_distribution) ? perfData.margin_distribution.map(v => Number(v) || 0) : [0, 0, 0, 0];
    const hasMargin = rawMargin.some(v => v > 0);
    chartInstances['chartMargin'] = new Chart(ctxMargin, {
      type: 'doughnut',
      data: {
        labels: hasMargin ? ['سطح عالی (A)', 'سطح متوازن (B)', 'سطح مشکوک (C)', 'سطح الماس (S)'] : ['بدون معامله در بازه'],
        datasets: [{
          data: hasMargin ? rawMargin : [1],
          backgroundColor: hasMargin ? ['#10B981', '#3B82F6', '#F59E0B', '#EC4899'] : ['rgba(148, 163, 184, 0.25)'],
          borderWidth: 0
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { position: 'bottom', labels: { boxWidth: 10, padding: 10, font: { weight: '800' }, color: textColor } }
        },
        cutout: '60%'
      }
    });
  }

  // 8. Duration vs Return Chart
  const ctxDur = document.getElementById('chartDuration');
  if (ctxDur) {
    const durData = Array.isArray(perfData.duration_counts) && perfData.duration_counts.length === 5
      ? perfData.duration_counts
      : [0, 0, 0, 0, 0];
    chartInstances['chartDuration'] = new Chart(ctxDur, {
      type: 'bar',
      data: {
        labels: ['< 1h', '1-4h', '4-12h', '12-24h', '> 24h'],
        datasets: [{
          label: 'تعداد ترید',
          data: durData,
          backgroundColor: 'rgba(245, 158, 11, 0.85)',
          borderRadius: 6
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { maxRotation: 0, minRotation: 0, autoSkip: false, font: { size: 10, weight: '800' }, color: textColor }
          },
          y: {
            grid: { display: true, drawOnChartArea: true, color: gridColor, tickColor: gridColor },
            border: { color: borderColor, dash: [3, 3] },
            ticks: { precision: 0, color: textColor }
          }
        }
      }
    });
  }
}

// ==================== LOAD REAL BACKEND PERFORMANCE DATA ====================
async function loadRealPerformance(tf = '30d') {
  currentTimeframe = tf;
  const reqId = ++perfRequestSeq;
  if (perfAbortController) {
    try { perfAbortController.abort(); } catch (e) {}
  }
  perfAbortController = new AbortController();
  const signal = perfAbortController.signal;
  const kpiWrap = document.getElementById('pnlMetrics');
  let renderedCached = false;

  // Render from short-lived local cache only if fresh
  try {
    const cachedPerfStr = localStorage.getItem('ibots_perf_page_cache_' + tf);
    if (cachedPerfStr) {
      const parsed = JSON.parse(cachedPerfStr);
      const cachedPerf = (parsed && parsed.data) ? parsed.data : parsed;
      const savedAt = (parsed && parsed.savedAt) ? Number(parsed.savedAt) : 0;
      const maxAgeMs = (tf === '1h' || tf === '24h') ? 45000 : 120000;
      if (!savedAt || (Date.now() - savedAt) > maxAgeMs || !cachedPerf || !cachedPerf.metrics) {
        localStorage.removeItem('ibots_perf_page_cache_' + tf);
      } else {
        lastPerfData = cachedPerf;
        applyPerfMetricsUI(cachedPerf);
        renderAllCharts(cachedPerf);
        fullDailyData = mapDailyTableItems(cachedPerf.daily_table);
        currentDailyPage = 0;
        renderDailyTable();
        renderedCached = true;
      }
    }
  } catch (e) {
    console.debug('Cached perf read failed:', e);
  }

  if (!renderedCached && kpiWrap) {
    kpiWrap.style.opacity = '0.55';
  }

  try {
    const [perfRes, histRes] = await Promise.all([
      fetch(`/api/v1/signals/performance?timeframe=${encodeURIComponent(tf)}`, { signal }),
      fetch(`/api/v1/signals/history?limit=100&timeframe=${encodeURIComponent(tf)}`, { signal })
    ]);

    if (!perfRes.ok) throw new Error('Performance API call failed');
    const perfData = await perfRes.json();
    const histData = histRes.ok ? await histRes.json() : { history: [] };

    // Prevent stale slower requests from overwriting newer timeframe selection
    if (reqId !== perfRequestSeq) return;

    lastPerfData = perfData;
    try {
      localStorage.setItem('ibots_perf_page_cache_' + tf, JSON.stringify({ savedAt: Date.now(), data: perfData }));
    } catch (e) {
      console.debug('Failed to write perf page cache:', e);
    }

    applyPerfMetricsUI(perfData);
    renderAllCharts(perfData);

    // Populate daily table strictly from verified backend data (clear if empty for timeframe)
    fullDailyData = mapDailyTableItems(perfData.daily_table);
    currentDailyPage = 0;
    renderDailyTable();
    renderClosedTradesTable(histData.history || []);

  } catch (err) {
    if (err && err.name === 'AbortError') return;
    console.error('Error fetching real performance:', err);
  } finally {
    if (reqId === perfRequestSeq && kpiWrap) {
      kpiWrap.style.opacity = '1';
    }
  }
}

// Robust Initialization (handles both loading and interactive/complete readyState)
function initPerformancePage() {
  const tfContainer = document.getElementById('pnlTimeframe');
  if (tfContainer) {
    tfContainer.querySelectorAll('.tf-btn').forEach(btn => {
      btn.addEventListener('click', (e) => {
        tfContainer.querySelectorAll('.tf-btn').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const tf = btn.getAttribute('data-tf') || '30d';
        loadRealPerformance(tf);
      });
    });
  }

  // Load real backend performance (default 30d)
    loadRealPerformance('30d').finally(() => {
      try {
        window.dispatchEvent(new CustomEvent('all-parameters-loaded'));
      } catch(e) {}
    });
}

// Instant theme synchronization for coordinate grids (supports both custom event & attribute change)
window.addEventListener('themechanged', () => {
  if (lastPerfData) renderAllCharts(lastPerfData);
});

const themeObserver = new MutationObserver((mutations) => {
  for (const m of mutations) {
    if (m.attributeName === 'data-theme' && lastPerfData) {
      renderAllCharts(lastPerfData);
      break;
    }
  }
});
themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initPerformancePage);
} else {
  initPerformancePage();
}
