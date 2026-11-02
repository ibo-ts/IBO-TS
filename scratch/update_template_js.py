with open('backend/static/js/template.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace /#profile with /profile
text = text.replace('href="/#profile"', 'href="/profile"')
text = text.replace("href: '/#profile'", "href: '/profile'")

# Replace /#dashboard with /dashboard
text = text.replace('href="/#dashboard"', 'href="/dashboard"')
text = text.replace("href: '/#dashboard'", "href: '/dashboard'")
text = text.replace('a[href="/#dashboard"]', 'a[href="/dashboard"]')

# Update syncDockState in template.js
old_sync = """    function syncDockState() {
      const curPath = path();
      const curHash = window.location.hash || '';
      dock.querySelectorAll('.tpl-dock-item').forEach(el => el.classList.remove('tpl-active'));
      if (curHash === '#dashboard') {
        const d = dock.querySelector('a[href="/#dashboard"]');
        if (d) d.classList.add('tpl-active');
      } else if (curPath === '/' || curPath === '/index.html' || curPath === '') {
        const h = dock.querySelector('.tpl-dock-center');
        if (h) h.classList.add('tpl-active');
      } else {
        dock.querySelectorAll('.tpl-dock-item:not(.tpl-dock-center)').forEach(el => {
          const href = el.getAttribute('href');
          if (href && href !== '#' && href.indexOf('#') === -1 && isActive(href)) {
            el.classList.add('tpl-active');
          }
        });
      }
    }"""

new_sync = """    function syncDockState() {
      const curPath = path();
      const curHash = window.location.hash || '';
      dock.querySelectorAll('.tpl-dock-item').forEach(el => el.classList.remove('tpl-active'));
      if (curPath === '/dashboard' || curPath === '/dashboard.html' || curHash === '#dashboard') {
        const d = dock.querySelector('a[href="/dashboard"]');
        if (d) d.classList.add('tpl-active');
      } else if (curPath === '/' || curPath === '/index.html' || curPath === '') {
        const h = dock.querySelector('.tpl-dock-center');
        if (h) h.classList.add('tpl-active');
      } else {
        dock.querySelectorAll('.tpl-dock-item:not(.tpl-dock-center)').forEach(el => {
          const href = el.getAttribute('href');
          if (href && href !== '#' && href.indexOf('#') === -1 && isActive(href)) {
            el.classList.add('tpl-active');
          }
        });
      }
    }"""

text_crlf = text.replace('\r\n', '\n')
old_sync_norm = old_sync.replace('\r\n', '\n')
new_sync_norm = new_sync.replace('\r\n', '\n')

if old_sync_norm in text_crlf:
    text_crlf = text_crlf.replace(old_sync_norm, new_sync_norm)
    print('Replaced syncDockState')
else:
    print('old_sync not matched directly, checking if replacement needed')

with open('backend/static/js/template.js', 'w', encoding='utf-8', newline='\r\n') as f:
    f.write(text_crlf)

print('template.js updated successfully')
