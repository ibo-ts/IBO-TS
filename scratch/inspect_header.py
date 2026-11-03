import subprocess
import json

chrome_path = r'C:\Program Files\Google\Chrome\Application\chrome.exe'
# We can run headless chrome with remote debugging or dump dom
js_code = """
(() => {
  const brand = document.querySelector('.brand-wrapper');
  const actions = document.querySelector('.header-actions');
  const container = document.querySelector('.header-container');
  return JSON.stringify({
    container: container ? { rect: container.getBoundingClientRect(), scrollWidth: container.scrollWidth } : null,
    brand: brand ? { rect: brand.getBoundingClientRect(), display: getComputedStyle(brand).display } : null,
    actions: actions ? { rect: actions.getBoundingClientRect(), innerHTML: actions.innerHTML } : null
  });
})()
"""

# Let's inspect using python
with open('scratch/inspect_dom.js', 'w', encoding='utf-8') as f:
    f.write(js_code)

print("Created inspect_dom.js")

