# -*- coding: utf-8 -*-

with open("backend/static/js/app.js", "rb") as f:
    raw = f.read()

# Let's inspect line 7370 to 7620
content = raw.decode("utf-8")

# Replace refreshLiveDashboardFeed
old_refresh = """function refreshLiveDashboardFeed() {



  if (document.visibilityState === 'hidden') return;



  if (!isDashboardActive()) return;



  if (!state.subscription || state.subscription.payment_status !== 'active') return;



  fetchSubscribedSignalsFeed();



}"""

new_refresh = """function refreshLiveDashboardFeed() {
  if (document.visibilityState === 'hidden') return;
  if (!isDashboardActive()) return;
  if (!state.subscription || state.subscription.payment_status !== 'active') return;
  updateDashboardMetrics();
}"""

# Replace renderDashboardAccessState and updateDashboardMetrics and fetchSubscribedSignalsFeed
import re

dash_func_pattern = r'function renderDashboardAccessState\(\) \{.*?function fetchSubscribedSignalsFeed\(\) \{.*?\n\}'

new_dash_funcs = """function renderDashboardAccessState() {
  const lockEl = document.getElementById('dashboardLockScreen');
  const unlockedEl = document.getElementById('dashboardUnlockedContent');

  const hasSub = state.subscription && state.subscription.payment_status === 'active';

  if (!hasSub) {
    if (lockEl) lockEl.style.display = 'block';
    if (unlockedEl) unlockedEl.style.display = 'none';
  } else {
    if (lockEl) lockEl.style.display = 'none';
    if (unlockedEl) unlockedEl.style.display = 'block';
    updateDashboardMetrics();
  }
}

async function updateDashboardMetrics() {
  if (!state.token) return;

  // 1. Subscription details
  if (state.subscription) {
    const planEl = document.getElementById('dashSubPlanName');
    if (planEl) planEl.textContent = state.subscription.plan_title || 'اشتراک فعال';
    const expEl = document.getElementById('dashSubExpiryCountdown');
    if (expEl) {
      if (state.subscription.countdown && state.subscription.countdown.formatted) {
        expEl.textContent = 'باقی‌مانده: ' + state.subscription.countdown.formatted;
      } else {
        expEl.textContent = 'فعال';
      }
    }
  }

  // 2. Exchange balance
  try {
    const res = await fetch('/api/v1/vault/balance', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${state.token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ exchange_id: 'binance', label: 'Primary' })
    });
    if (res.ok) {
      const bData = await res.json();
      if (bData.success && bData.data && bData.data.total_usdt !== undefined) {
        const balEl = document.getElementById('dashTotalBalance');
        if (balEl) balEl.textContent = Number(bData.data.total_usdt).toFixed(2) + ' USDT';
      }
    }
  } catch(e) {}

  // 3. Active open signals count
  try {
    const res = await fetch('/api/v1/signals/live?limit=100', {
      headers: { 'Authorization': `Bearer ${state.token}` }
    });
    if (res.ok) {
      const d = await res.json();
      const countEl = document.getElementById('dashActiveSignalsCount');
      if (countEl) {
        if (d && d.signals && Array.isArray(d.signals)) {
          countEl.textContent = d.signals.length;
        } else {
          countEl.textContent = '۰';
        }
      }
    }
  } catch(e) {}
}

async function fetchSubscribedSignalsFeed() {
  return updateDashboardMetrics();
}"""

content = re.sub(dash_func_pattern, new_dash_funcs, content, flags=re.DOTALL)

with open("backend/static/js/app.js", "wb") as f:
    f.write(content.encode("utf-8"))

print("app.js updated successfully!")

