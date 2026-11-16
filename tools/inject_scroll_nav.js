const fs = require('fs');

let js = fs.readFileSync('backend/static/js/template.js', 'utf8');

const scrollListenerCode = `
  // Living Scroll-Aware Dynamic Header & Navbar
  function initScrollAwareNavbar() {
    let lastY = 0;
    const header = document.querySelector('.site-header.tpl-header');
    if (!header) return;
    window.addEventListener('scroll', function () {
      const currentY = window.pageYOffset || document.documentElement.scrollTop;
      if (currentY > 40) {
        header.classList.add('scrolled');
      } else {
        header.classList.remove('scrolled');
      }
      lastY = currentY;
    }, { passive: true });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initScrollAwareNavbar);
  } else {
    initScrollAwareNavbar();
  }
`;

if (!js.includes('initScrollAwareNavbar')) {
  js = js.replace('window.addEventListener(\'load\', syncApkAndMarketFlags);', 'window.addEventListener(\'load\', syncApkAndMarketFlags);\n' + scrollListenerCode);
  fs.writeFileSync('backend/static/js/template.js', js, 'utf8');
  console.log('Successfully injected scroll-aware header listener into template.js');
} else {
  console.log('Scroll listener already present.');
}
