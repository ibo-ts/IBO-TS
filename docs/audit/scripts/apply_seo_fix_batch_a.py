# -*- coding: utf-8 -*-
"""Batch A: server-side-only SEO/PWA fixes (no APK rebuild, no PnL edits).

1. Replace dual GA4/GTM loading with one container per domain.
2. Add a hostname-aware PWA manifest link + an English manifest.
Applies the same change to the three SPA shells and to both static trees.
"""
import os, re, json

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

SHELLS = [
    os.path.join(ROOT, 'frontend', 'index.html'),
    os.path.join(ROOT, 'backend', 'static', 'index.html'),
    os.path.join(ROOT, 'pages', 'index.html'),
]

MARKER_START = '<!-- Google Tag Manager & Google Analytics 4'
MARKER_END = '<!-- End Google Tag Manager & Google Analytics 4 -->'

NEW_ANALYTICS = '''    <!-- Analytics: exactly one GA4 property + one GTM container per domain -->
    <script>
      (function (w, d) {
        var host = (w.location.hostname || '').toLowerCase();
        var isIr = host.indexOf('ibo-ts.ir') !== -1;
        var gaId = isIr ? 'G-VSQ9QVPZ1B' : 'G-XE3NG3M502';
        var gtmId = isIr ? 'GTM-5SGSGT9M' : 'GTM-NKM4X3ZS';
        w.dataLayer = w.dataLayer || [];
        function gtag(){ w.dataLayer.push(arguments); }
        w.gtag = gtag;
        gtag('js', new Date());
        gtag('config', gaId, { send_page_view: true, cookie_domain: 'auto' });

        var a = d.createElement('script');
        a.async = true;
        a.src = 'https://www.googletagmanager.com/gtag/js?id=' + gaId;
        d.head.appendChild(a);

        w.dataLayer.push({ 'gtm.start': new Date().getTime(), event: 'gtm.js' });
        var g = d.createElement('script');
        g.async = true;
        g.src = 'https://www.googletagmanager.com/gtm.js?id=' + gtmId;
        d.head.appendChild(g);
      })(window, document);
    </script>'''

MANIFEST_LINK = '    <link id="pwa-manifest" rel="manifest" href="/manifest.json" />\n'
MANIFEST_JS = """        var manifestLink = document.getElementById('pwa-manifest');
        if (manifestLink && isCom) manifestLink.href = '/manifest.en.json';
"""

MANIFEST_EN = {
    "name": "IBO-TS - AI Trading Assistant",
    "short_name": "IBO-TS",
    "description": "Algorithmic crypto trading signals and risk tools across 18 exchanges.",
    "lang": "en",
    "dir": "ltr",
    "start_url": "/",
    "scope": "/",
    "display": "standalone",
    "background_color": "#ffffff",
    "theme_color": "#4F46E5",
    "icons": [
        {"src": "/assets/ibo_logo.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"},
        {"src": "/assets/ibots_logo_transparent.png", "sizes": "512x512", "type": "image/png", "purpose": "any"}
    ]
}

def main():
    for p in SHELLS:
        t = open(p, encoding='utf-8').read()
        before = len(t)

        # 1) analytics block
        if MARKER_START in t and MARKER_END in t:
            s = t.find(MARKER_START)
            s = t.rfind('\n', 0, s) + 1
            e = t.find(MARKER_END, s) + len(MARKER_END)
            t = t[:s] + NEW_ANALYTICS + t[e:]
        elif '<!-- Analytics: exactly one GA4 property' not in t:
            raise RuntimeError('analytics marker not found in ' + p)

        # 2) manifest link
        anchor = '<link id="seo-alt-default" rel="alternate" hreflang="x-default" href="https://ibo-ts.com/" />'
        if anchor in t and 'id="pwa-manifest"' not in t:
            line_end = t.find('\n', t.find(anchor)) + 1
            t = t[:line_end] + MANIFEST_LINK + t[line_end:]

        # 3) manifest switch in existing head script
        js_anchor = "        document.documentElement.lang = isEn ? 'en' : 'fa';"
        if js_anchor in t and "manifestLink = document.getElementById" not in t:
            t = t.replace(js_anchor, MANIFEST_JS + js_anchor, 1)

        open(p, 'w', encoding='utf-8').write(t)
        print('%-45s %d -> %d bytes' % (os.path.relpath(p, ROOT), before, len(t)))

    for base in ('backend/static', 'pages', 'frontend/public'):
        d = os.path.join(ROOT, base)
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, 'manifest.en.json')
        with open(p, 'w', encoding='utf-8') as fh:
            json.dump(MANIFEST_EN, fh, ensure_ascii=False, indent=2)
        print('wrote', os.path.relpath(p, ROOT))

if __name__ == '__main__':
    main()
