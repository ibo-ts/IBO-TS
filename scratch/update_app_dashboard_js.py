# -*- coding: utf-8 -*-

with open("backend/static/js/app.js", "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update showDashboardView
old_show_dash = """function showDashboardView() {
  if (!state.token) {
    openAuthModal('login');
    return;
  }
  const dashEl = document.getElementById('dashboardSection');
  if (dashEl) {
    dashEl.classList.add('active');
    dashEl.scrollIntoView({ behavior: 'smooth' });
    renderDashboardAccessState();
    refreshTelegramCard();
  }
}"""

new_show_dash = """function showDashboardView() {
  if (!state.token) {
    openAuthModal('login');
    return;
  }
  const dashEl = document.getElementById('dashboardSection');
  if (dashEl) {
    dashEl.classList.add('active');
    dashEl.scrollIntoView({ behavior: 'smooth' });
    renderDashboardAccessState();
  }
}"""

# 2. Add updateDashboardMetrics & update count in fetchSubscribedSignalsFeed
metrics_func = """
async function updateDashboardMetrics() {
  if (!state.token) return;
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
}
"""

old_access_state = """    fetchSubscribedSignalsFeed();
    fetchUserTradingSettings();
  }
}"""

new_access_state = """    fetchSubscribedSignalsFeed();
    updateDashboardMetrics();
  }
}"""

content_norm = content.replace("\r\n", "\n")

# Replace whitespace normalized
import re

old_show_pattern = re.compile(
    r"function showDashboardView\(\)\s*\{[\s\S]*?refreshTelegramCard\(\);\s*\}",
    re.MULTILINE
)
if old_show_pattern.search(content_norm):
    content_norm = old_show_pattern.sub(new_show_dash, content_norm, count=1)
    print("Updated showDashboardView.")
else:
    print("old_show_pattern not found")

old_access_pattern = re.compile(
    r"fetchSubscribedSignalsFeed\(\);\s*fetchUserTradingSettings\(\);\s*\}\s*\}",
    re.MULTILINE
)
if old_access_pattern.search(content_norm):
    content_norm = old_access_pattern.sub(new_access_state + "\n" + metrics_func, content_norm, count=1)
    print("Updated renderDashboardAccessState and added updateDashboardMetrics.")
else:
    print("old_access_pattern not found")

# Update active signals count display
count_target = "if (requestSeq !== liveFeedRequestSeq) return;"
count_add = """
      const activeCountEl = document.getElementById('dashActiveSignalsCount');
      if (activeCountEl) {
        activeCountEl.textContent = (data.signals || []).length;
      }"""

if count_target in content_norm:
    content_norm = content_norm.replace(count_target, count_target + count_add, 1)
    print("Added dashActiveSignalsCount update.")
else:
    print("count_target not found")

with open("backend/static/js/app.js", "w", encoding="utf-8") as f:
    f.write(content_norm)

print("app.js updated successfully.")

