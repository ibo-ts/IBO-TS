with open('backend/static/js/app.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace showProfileView
old_prof = """function showProfileView() {
  if (!state.token) { openAuthModal('login'); return; }
  const prof = document.getElementById('profileSection');
  const dash = document.getElementById('dashboardSection');
  if (!prof) return;
  if (dash) dash.classList.remove('active');
  prof.classList.add('active');
  fillProfileForm();
  fetchUserProfile().then(fillProfileForm);
  prof.scrollIntoView({ behavior: 'smooth', block: 'start' });
}"""

new_prof = """function showProfileView() {
  if (!state.token) { openAuthModal('login'); return; }
  if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
    window.location.href = '/profile';
    return;
  }
  fillProfileForm();
  fetchUserProfile().then(fillProfileForm);
}"""

# Replace showDashboardView
old_dash = """function showDashboardView() {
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

new_dash = """function showDashboardView() {
  if (!state.token) {
    openAuthModal('login');
    return;
  }
  if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
    window.location.href = '/dashboard';
    return;
  }
  renderDashboardAccessState();
}"""

# Normalize spaces/newlines for replacement
import re

# Replace showProfileView pattern
text = re.sub(
    r'function showProfileView\(\)\s*\{[\s\S]*?prof\.scrollIntoView\(\{ behavior: \'smooth\', block: \'start\' \}\);\s*\}',
    new_prof,
    text
)

# Replace showDashboardView pattern
text = re.sub(
    r'function showDashboardView\(\)\s*\{[\s\S]*?renderDashboardAccessState\(\);\s*\}\s*\}',
    new_dash,
    text
)

# Update hashchange listener
old_hash = """window.addEventListener('hashchange', function () {
  const h = (location.hash || '').replace(/^#/, '');
  if (h === 'profile') showProfileView();
  else if (h === 'dashboard') showDashboardView();
  else if (h === 'login') openAuthModal('login');
  else if (h === 'register') openAuthModal('register');
});"""

new_hash = """window.addEventListener('hashchange', function () {
  const h = (location.hash || '').replace(/^#/, '');
  if (h === 'profile') {
    if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
      window.location.href = '/profile';
    } else {
      showProfileView();
    }
  } else if (h === 'dashboard') {
    if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
      window.location.href = '/dashboard';
    } else {
      showDashboardView();
    }
  } else if (h === 'login') {
    openAuthModal('login');
  } else if (h === 'register') {
    openAuthModal('register');
  }
});"""

text = re.sub(
    r'window\.addEventListener\(\'hashchange\',\s*function\s*\(\)\s*\{[\s\S]*?else\s*if\s*\(h\s*===\s*\'register\'\)\s*openAuthModal\(\'register\'\);\s*\}\);',
    new_hash,
    text
)

# Update DOM init hash checks
old_dom_hash = """    const currentHash = (location.hash || '').replace(/^#/, '');
    if (currentHash === 'dashboard') showDashboardView();
    if (currentHash === 'profile') showProfileView();"""

new_dom_hash = """    const currentHash = (location.hash || '').replace(/^#/, '');
    if (currentHash === 'dashboard') {
      if (window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html') {
        window.location.href = '/dashboard';
      } else {
        showDashboardView();
      }
    }
    if (currentHash === 'profile') {
      if (window.location.pathname !== '/profile' && window.location.pathname !== '/profile.html') {
        window.location.href = '/profile';
      } else {
        showProfileView();
      }
    }"""

text = text.replace(old_dom_hash, new_dom_hash)

with open('backend/static/js/app.js', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text)

print('app.js updated successfully')
