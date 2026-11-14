/* ==========================================================================
   IBO-TS Jev System-1 Copilot & Risk Shield (Web, PWA & Android WebView)
   Strict ASCII numerals (en-US), CSS-variable dark/light styling, Escape modal.
   ========================================================================== */
(function () {
  'use strict';

  function getToken() {
    try { return localStorage.getItem('ibots_token'); } catch (e) { return null; }
  }

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function notifyHaptic(kind) {
    try {
      if (window.IboApp && typeof window.IboApp.triggerHaptic === 'function') {
        window.IboApp.triggerHaptic(kind || 'light');
      }
    } catch (e) {}
  }

  function verdictMeta(verdict) {
    const v = String(verdict || '').toUpperCase();
    if (v === 'APPROVE') {
      return { label: 'تایید ورود (APPROVE)', bg: 'rgba(16,185,129,0.14)', color: '#10B981', border: 'rgba(16,185,129,0.35)' };
    }
    if (v === 'TIGHTEN_TP') {
      return { label: 'تایید مشروط — تعدیل TP', bg: 'rgba(245,158,11,0.14)', color: '#F59E0B', border: 'rgba(245,158,11,0.35)' };
    }
    if (v === 'REJECT') {
      return { label: 'رد سیگنال — ریسک بالا', bg: 'rgba(239,68,68,0.14)', color: '#EF4444', border: 'rgba(239,68,68,0.35)' };
    }
    return { label: v || 'در حال بررسی', bg: 'rgba(99,102,241,0.12)', color: 'var(--brand-indigo)', border: 'rgba(99,102,241,0.3)' };
  }

  async function renderHealthBar(containerId) {
    const el = document.getElementById(containerId);
    if (!el) return;
    try {
      const [engRes, aiRes] = await Promise.all([
        fetch('/api/v1/signals/engine-status').then((r) => (r.ok ? r.json() : null)).catch(() => null),
        fetch('/api/v1/ai/engine-health').then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]);
      const scanner = (engRes && engRes.scanner) || {};
      const gateStats = scanner.gate_stats || {};
      const btc = gateStats.btc_macro || {};
      const jev = gateStats.jev || {};
      const counters = gateStats.counters || {};
      const aiEngine = (aiRes && aiRes.active_engine) || {};
      const provs = (aiRes && aiRes.providers) || {};

      const trend = String(btc.trend || 'NEUTRAL').toUpperCase();
      const btcColor = trend === 'BUY' ? '#10B981' : (trend === 'SELL' ? '#EF4444' : '#64748B');
      const btcChg = Number(btc.chg_24h || 0);
      const jevLabel = esc(aiEngine.jev_model || jev.last_model || 'typesafe/jev-1.14');
      const strictVal = Number(scanner.engine_strictness != null ? scanner.engine_strictness : 55);
      const orReady = Number((provs.openrouter && provs.openrouter.active_or_ready) || 0);
      const gmReady = Number((provs.gemini && provs.gemini.active_or_ready) || 0);

      el.innerHTML =
        '<div style="display:flex; flex-wrap:wrap; gap:0.65rem; align-items:center; justify-content:space-between; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:16px; padding:0.85rem 1.15rem; margin-bottom:1.25rem;">' +
          '<div style="display:flex; align-items:center; gap:0.6rem; flex-wrap:wrap;">' +
            '<span style="display:inline-flex; align-items:center; gap:0.35rem; background:rgba(99,102,241,0.12); color:var(--brand-indigo); padding:0.28rem 0.7rem; border-radius:999px; font-size:0.78rem; font-weight:800;">' +
              '<i class="bi bi-cpu-fill"></i> هسته Jev: <span class="mono">' + jevLabel + '</span>' +
            '</span>' +
            '<span style="display:inline-flex; align-items:center; gap:0.35rem; background:rgba(148,163,184,0.12); color:' + btcColor + '; padding:0.28rem 0.7rem; border-radius:999px; font-size:0.78rem; font-weight:800;">' +
              '<i class="bi bi-currency-bitcoin"></i> رژیم BTC: <span class="mono">' + esc(trend) + ' (' + (btcChg >= 0 ? '+' : '') + btcChg.toFixed(2) + '%)</span>' +
            '</span>' +
            '<span style="display:inline-flex; align-items:center; gap:0.35rem; background:rgba(16,185,129,0.1); color:#10B981; padding:0.28rem 0.7rem; border-radius:999px; font-size:0.78rem; font-weight:800;">' +
              '<i class="bi bi-shield-check"></i> سخت‌گیری: <span class="mono">' + strictVal + '%</span> | وتوی Jev: <span class="mono">' + Number(jev.rejected || counters.jev_veto || 0).toLocaleString('en-US') + '</span>' +
            '</span>' +
          '</div>' +
          '<div style="font-size:0.76rem; color:var(--text-muted); font-weight:700;">' +
            'کلیدهای آماده Auto-Switcher: <span class="mono" style="color:var(--text-heading);">OR ' + orReady + ' | Gemini ' + gmReady + '</span>' +
          '</div>' +
        '</div>';
    } catch (e) {}
  }

  async function mountAuditAndRiskPanel(containerId) {
    const host = document.getElementById(containerId);
    if (!host) return;
    const token = getToken();
    if (!token) return;

    host.innerHTML =
      '<div class="pnl-glass-card pnl-glow-indigo" style="margin-top:1.75rem;">' +
        '<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.75rem; margin-bottom:1.15rem; padding-bottom:0.85rem; border-bottom:1.5px solid var(--border-light);">' +
          '<div style="display:flex; align-items:center; gap:0.7rem;">' +
            '<div style="width:42px; height:42px; border-radius:12px; background:rgba(99,102,241,0.14); color:var(--brand-indigo); display:flex; align-items:center; justify-content:center; font-size:1.3rem;">' +
              '<i class="bi bi-cpu-fill"></i>' +
            '</div>' +
            '<div>' +
              '<h3 style="margin:0; font-size:1.05rem; font-weight:900; color:var(--text-heading);">دستیار هوشمند Jev System-1 و ممیزی ریسک</h3>' +
              '<span style="font-size:0.78rem; color:var(--text-muted);">ممیزی احتمالات معامله، سقف اهرم ضدلیکوئید و پایش زنده ریسک حساب</span>' +
            '</div>' +
          '</div>' +
          '<span id="jevPanelEngineChip" class="mono font-bold" style="font-size:0.75rem; color:#10B981; background:rgba(16,185,129,0.12); padding:0.28rem 0.75rem; border-radius:999px; border:1px solid rgba(16,185,129,0.3);">Jev 1.14 + Auto-Switcher</span>' +
        '</div>' +
        '<div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 280px), 1fr)); gap:1.25rem;">' +
          '<div>' +
            '<h4 style="font-size:0.92rem; font-weight:900; color:var(--text-heading); margin:0 0 0.75rem; display:flex; align-items:center; gap:0.4rem;">' +
              '<i class="bi bi-shield-check" style="color:var(--brand-indigo);"></i> ممیزی سریع قبل از معامله (Pre-Trade Audit)' +
            '</h4>' +
            '<form id="jevAuditForm" style="display:grid; grid-template-columns:1fr 1fr; gap:0.65rem;">' +
              '<input id="jevAuditSymbol" type="text" value="BTCUSDT" placeholder="نماد (BTCUSDT)" required style="padding:0.6rem 0.8rem; border-radius:12px; border:1.5px solid var(--border-light); background:var(--canvas-bg); color:var(--text-heading); font-family:JetBrains Mono,monospace; font-weight:800; font-size:0.88rem;">' +
              '<select id="jevAuditDir" style="padding:0.6rem 0.8rem; border-radius:12px; border:1.5px solid var(--border-light); background:var(--canvas-bg); color:var(--text-heading); font-size:0.88rem; font-weight:800;">' +
                '<option value="BUY">خرید (LONG)</option>' +
                '<option value="SELL">فروش (SHORT)</option>' +
              '</select>' +
              '<input id="jevAuditTp" type="number" step="0.1" min="0.2" max="15" value="2.0" placeholder="TP %" style="padding:0.6rem 0.8rem; border-radius:12px; border:1.5px solid var(--border-light); background:var(--canvas-bg); color:var(--text-heading); font-family:JetBrains Mono,monospace; font-weight:800; font-size:0.88rem;">' +
              '<input id="jevAuditSl" type="number" step="0.1" min="0.2" max="15" value="2.0" placeholder="SL %" style="padding:0.6rem 0.8rem; border-radius:12px; border:1.5px solid var(--border-light); background:var(--canvas-bg); color:var(--text-heading); font-family:JetBrains Mono,monospace; font-weight:800; font-size:0.88rem;">' +
              '<button id="jevAuditSubmit" type="submit" class="btn btn-primary btn-sm" style="grid-column:1 / -1; justify-content:center; font-weight:900; min-height:42px; border-radius:12px;">' +
                '<i class="bi bi-shield-check"></i> استعلام و ممیزی لحظه‌ای از Jev' +
              '</button>' +
            '</form>' +
            '<div id="jevAuditOutput" style="margin-top:0.85rem; font-size:0.82rem; color:var(--text-muted); line-height:1.7;">برای بررسی ریسک و سقف اهرم ایمن یک نماد، دکمه بالا را بزنید.</div>' +
          '</div>' +
          '<div id="jevRiskSnapshotBox" style="background:var(--canvas-subtle); border:1.5px solid var(--border-light); border-radius:16px; padding:1.15rem;">' +
            '<h4 style="font-size:0.92rem; font-weight:900; color:var(--text-heading); margin:0 0 0.75rem; display:flex; align-items:center; gap:0.4rem;">' +
              '<i class="bi bi-activity" style="color:#10B981;"></i> پایش هوشمند ریسک پرتفوی' +
            '</h4>' +
            '<div id="jevRiskSnapshotBody" style="font-size:0.82rem; color:var(--text-muted); line-height:1.8;">در حال دریافت وضعیت ریسک پرتفوی...</div>' +
          '</div>' +
        '</div>' +
      '</div>';

    // Load AI Engine status badge
    fetch('/api/v1/ai/engine-health').then((r) => (r.ok ? r.json() : null)).then((d) => {
      const chip = document.getElementById('jevPanelEngineChip');
      if (chip && d && d.active_engine) {
        chip.textContent = (d.active_engine.jev_model || 'typesafe/jev-1.14') + ' + ' + (d.active_engine.model || 'free');
      }
    }).catch(() => {});

    // Load Risk Dashboard snapshot for bot users
    fetch('/api/v1/ai/risk-dashboard', { headers: { 'Authorization': 'Bearer ' + token } })
      .then(async (r) => ({ status: r.status, data: await r.json().catch(() => ({})) }))
      .then((res) => {
        const body = document.getElementById('jevRiskSnapshotBody');
        if (!body) return;
        if (res.status === 403) {
          body.innerHTML = 'نمای کامل VaR و لیکویید پرتفوی مخصوص پلن‌های دارای افزونه ربات است؛ ابزار ممیزی Jev در سمت راست برای اشتراک شما فعال است.';
          return;
        }
        if (res.status !== 200 || !res.data) {
          body.innerHTML = 'در حال حاضر امکان دریافت اطلاعات ریسک پرتفوی وجود ندارد.';
          return;
        }
        const d = res.data;
        const recs = Array.isArray(d.recommendations) ? d.recommendations.slice(0, 3) : [];
        body.innerHTML =
          '<div style="display:grid; grid-template-columns:1fr 1fr; gap:0.5rem; margin-bottom:0.65rem;">' +
            '<div>امتیاز ریسک: <strong class="mono" style="color:var(--text-heading);">' + Number(d.risk_score || 0).toFixed(1) + '/100</strong></div>' +
            '<div>سقف اهرم ایمن: <strong class="mono" style="color:#10B981;">' + Number(d.safe_leverage_hint || 10) + 'x</strong></div>' +
            '<div>VaR 95%: <strong class="mono">$' + Number(d.portfolio_var_95 || 0).toFixed(2) + '</strong></div>' +
            '<div>افت جاری: <strong class="mono">' + Number(d.current_drawdown || 0).toFixed(2) + '%</strong></div>' +
          '</div>' +
          '<ul style="margin:0; padding-inline-start:1.1rem; color:var(--text-body);">' +
            recs.map((rc) => '<li>' + esc(rc) + '</li>').join('') +
          '</ul>';
      }).catch(() => {});

    // Bind interactive Jev Pre-Trade Audit form
    const form = document.getElementById('jevAuditForm');
    if (form) {
      form.addEventListener('submit', async function (ev) {
        ev.preventDefault();
        const out = document.getElementById('jevAuditOutput');
        const btn = document.getElementById('jevAuditSubmit');
        const sym = (document.getElementById('jevAuditSymbol').value || 'BTCUSDT').trim().toUpperCase();
        const dir = document.getElementById('jevAuditDir').value || 'BUY';
        const tp = parseFloat(document.getElementById('jevAuditTp').value || '2.0') || 2.0;
        const sl = parseFloat(document.getElementById('jevAuditSl').value || '2.0') || 2.0;
        if (btn) btn.disabled = true;
        if (out) out.innerHTML = '<span style="color:var(--brand-indigo); font-weight:700;">در حال استعلام از Jev System-1...</span>';
        try {
          const res = await fetch('/api/v1/ai/jev-audit', {
            method: 'POST',
            headers: { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json' },
            body: JSON.stringify({ symbol: sym, direction: dir, tp_pct: tp, sl_pct: sl, confidence: 85.0 }),
          });
          const data = await res.json().catch(() => ({}));
          if (!res.ok) {
            if (out) out.textContent = data.detail || 'برای استفاده از ممیزی Jev، اشتراک فعال لازم است.';
            return;
          }
          notifyHaptic(data.verdict === 'REJECT' ? 'warning' : 'success');
          const m = verdictMeta(data.verdict);
          if (out) {
            out.innerHTML =
              '<div style="background:' + m.bg + '; border:1px solid ' + m.border + '; border-radius:12px; padding:0.75rem 0.9rem;">' +
                '<div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem; margin-bottom:0.35rem;">' +
                  '<strong style="color:' + m.color + ';">' + esc(m.label) + '</strong>' +
                  '<span class="mono" style="font-size:0.72rem; color:var(--text-muted);">' + esc(data.model) + ' (' + esc(data.data_source) + ')</span>' +
                '</div>' +
                '<div style="color:var(--text-heading); font-weight:700; font-size:0.82rem;">' + esc(data.summary_fa) + '</div>' +
              '</div>';
          }
        } catch (err) {
          if (out) out.textContent = 'خطا در برقراری ارتباط با سرویس Jev.';
        } finally {
          if (btn) btn.disabled = false;
        }
      });
    }
  }

  function ensureModal() {
    let modal = document.getElementById('iboJevSignalModal');
    if (modal) return modal;
    modal = document.createElement('div');
    modal.id = 'iboJevSignalModal';
    modal.style.cssText = 'position:fixed; inset:0; z-index:9999; background:rgba(15,23,42,0.72); display:none; align-items:center; justify-content:center; padding:1rem; backdrop-filter:blur(4px);';
    modal.innerHTML =
      '<div role="dialog" aria-modal="true" style="width:100%; max-width:540px; background:var(--canvas-card); border:1.5px solid var(--border-light); border-radius:20px; padding:1.4rem 1.5rem; box-shadow:0 24px 60px rgba(0,0,0,0.35); color:var(--text-heading);">' +
        '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.85rem; padding-bottom:0.75rem; border-bottom:1px solid var(--border-light);">' +
          '<h3 id="iboJevModalTitle" style="margin:0; font-size:1.05rem; font-weight:900;">تحلیل هوشمند Jev System-1</h3>' +
          '<button type="button" id="iboJevModalClose" aria-label="بستن" style="background:none; border:none; font-size:1.35rem; color:var(--text-muted); cursor:pointer;">&times;</button>' +
        '</div>' +
        '<div id="iboJevModalBody" style="font-size:0.86rem; line-height:1.85; color:var(--text-body);">در حال تحلیل...</div>' +
      '</div>';
    document.body.appendChild(modal);

    const closeModal = function () { modal.style.display = 'none'; };
    document.getElementById('iboJevModalClose').addEventListener('click', closeModal);
    modal.addEventListener('click', function (ev) { if (ev.target === modal) closeModal(); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && modal.style.display === 'flex') closeModal(); });
    return modal;
  }

  async function openSignalModal(sig) {
    const modal = ensureModal();
    const titleEl = document.getElementById('iboJevModalTitle');
    const bodyEl = document.getElementById('iboJevModalBody');
    const symbol = String(sig.symbol || 'BTCUSDT').toUpperCase();
    const direction = String(sig.direction || 'BUY').toUpperCase();
    const token = getToken();

    titleEl.textContent = 'تحلیل هوشمند Jev برای ' + symbol + ' (' + direction + ')';
    bodyEl.innerHTML = '<div style="text-align:center; padding:1.25rem; color:var(--brand-indigo); font-weight:800;">در حال دریافت ارزیابی از Jev و Auto-Switcher...</div>';
    modal.style.display = 'flex';
    notifyHaptic('light');

    if (!token) {
      bodyEl.textContent = 'برای مشاهده تحلیل اختصاصی Jev، ابتدا وارد حساب کاربری دارای اشتراک شوید.';
      return;
    }

    try {
      const headers = { 'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json' };
      const [auditRes, expRes] = await Promise.all([
        fetch('/api/v1/ai/jev-audit', {
          method: 'POST',
          headers: headers,
          body: JSON.stringify({
            symbol: symbol,
            direction: direction,
            entry_price: Number(sig.entry_price || 0),
            tp_pct: Number(sig.tp_pct || 1.8),
            sl_pct: Number(sig.sl_pct || 1.8),
            timeframe: String(sig.timeframe || '15m'),
            confidence: Number(sig.confidence_score || 85),
          }),
        }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
        fetch('/api/v1/ai/explain-signal', {
          method: 'POST',
          headers: headers,
          body: JSON.stringify({
            symbol: symbol,
            signal_type: direction,
            entry_price: Number(sig.entry_price || 1),
            tp_price: Number(sig.tp_price || 1.02),
            sl_price: Number(sig.sl_price || 0.98),
            tp_pct: Number(sig.tp_pct || 1.8),
            sl_pct: Number(sig.sl_pct || 1.8),
            confidence: Number(sig.confidence_score || 85),
            timeframe: String(sig.timeframe || '15m'),
          }),
        }).then((r) => (r.ok ? r.json() : null)).catch(() => null),
      ]);

      const isBuy = direction === 'BUY';
      const dirChip = isBuy
        ? '<span class="chip-direction chip-long"><i class="bi bi-arrow-up-right-circle-fill"></i> خرید (LONG)</span>'
        : '<span class="chip-direction chip-short"><i class="bi bi-arrow-down-right-circle-fill"></i> فروش (SHORT)</span>';
      const levBadge = '<span class="signal-chip chip-lev"><i class="bi bi-speedometer2"></i> اهرم ' + esc(sig.safe_max_leverage || sig.leverage || 10) + 'x</span>';
      const entryFormatted = esc(sig.entry_price || '—');
      const tpFormatted = esc(sig.tp_price || '—');
      const slFormatted = esc(sig.sl_price || '—');

      let html =
        '<div style="background:var(--canvas-subtle); border:1.5px solid var(--border-light); border-radius:14px; padding:0.85rem 1rem; margin-bottom:1rem;">' +
          '<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem;">' +
            '<div style="display:flex; align-items:center; gap:0.5rem;"><strong style="font-size:1.1rem; color:var(--text-heading);">' + esc(symbol) + '</strong> ' + levBadge + '</div>' +
            dirChip +
          '</div>' +
          '<div style="display:grid; grid-template-columns:repeat(3, 1fr); gap:0.5rem; text-align:center;">' +
            '<div style="background:var(--canvas-bg); padding:0.45rem; border-radius:10px; border:1px solid var(--border-light);"><span style="font-size:0.72rem; color:var(--text-muted); display:block;">ورود</span><strong class="mono font-black">' + entryFormatted + '</strong></div>' +
            '<div style="background:rgba(16,185,129,0.08); padding:0.45rem; border-radius:10px; border:1px solid rgba(16,185,129,0.25);"><span style="font-size:0.72rem; color:#10B981; display:block;">تارگت</span><strong class="mono font-black" style="color:#10B981;">' + tpFormatted + '</strong></div>' +
            '<div style="background:rgba(239,68,68,0.08); padding:0.45rem; border-radius:10px; border:1px solid rgba(239,68,68,0.25);"><span style="font-size:0.72rem; color:#EF4444; display:block;">حد ضرر</span><strong class="mono font-black" style="color:#EF4444;">' + slFormatted + '</strong></div>' +
          '</div>' +
        '</div>';

      if (auditRes) {
        const m = verdictMeta(auditRes.verdict);
        html +=
          '<div style="background:' + m.bg + '; border:1.5px solid ' + m.border + '; border-radius:14px; padding:0.85rem 1rem; margin-bottom:0.85rem;">' +
            '<div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; margin-bottom:0.35rem;">' +
              '<strong style="color:' + m.color + '; font-size:0.95rem;">' + esc(m.label) + '</strong>' +
              '<span class="mono" style="font-size:0.74rem; color:var(--text-muted);">' + esc(auditRes.model) + '</span>' +
            '</div>' +
            '<div style="font-weight:700; font-size:0.86rem; color:var(--text-heading);">' + esc(auditRes.summary_fa) + '</div>' +
          '</div>';
      }
      if (expRes) {
        html +=
          '<div style="background:var(--canvas-bg); border:1.5px solid var(--border-light); border-radius:14px; padding:0.85rem 1rem;">' +
            '<div style="font-weight:900; color:var(--text-heading); margin-bottom:0.4rem; font-size:0.9rem;">' + esc(expRes.risk_assessment) + '</div>' +
            '<div style="white-space:pre-line; color:var(--text-body); font-size:0.84rem; line-height:1.8;">' + esc(expRes.explanation) + '</div>' +
          '</div>';
      }

      html +=
        '<div style="margin-top:1.15rem;">' +
          '<button type="button" id="btnJevModalQuickTrade" class="btn btn-emerald btn-lg" style="width:100%; justify-content:center; font-weight:900; min-height:46px; border-radius:14px;">' +
            '<i class="bi bi-lightning-charge-fill"></i> ثبت سفارش سریع این سیگنال' +
          '</button>' +
        '</div>';

      bodyEl.innerHTML = html || 'امکان دریافت پاسخ تحلیل در این لحظه وجود ندارد.';
      const qtBtn = document.getElementById('btnJevModalQuickTrade');
      if (qtBtn) {
        qtBtn.addEventListener('click', function() {
          modal.style.display = 'none';
          if (typeof window.openQuickTradeModal === 'function') {
            window.openQuickTradeModal(sig);
          }
        });
      }
    } catch (err) {
      bodyEl.textContent = 'خطا در دریافت تحلیل سیگنال.';
    }
  }

  window.IboJevCopilot = {
    renderHealthBar: renderHealthBar,
    mountAuditAndRiskPanel: mountAuditAndRiskPanel,
    openSignalModal: openSignalModal,
  };
})();

