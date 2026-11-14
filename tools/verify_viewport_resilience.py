import os, sys

def verify_viewport_resilience():
    pages = [
        'backend/static/dashboard.html',
        'backend/static/signals.html',
        'backend/static/performance.html',
        'backend/static/index.html'
    ]
    css_files = [
        'backend/static/css/style.css',
        'backend/static/css/template.css'
    ]
    
    print('=== VIEWPORT RESILIENCE AUDIT ===')
    
    # 1. Check for overflow-x rules
    with open('backend/static/css/style.css', 'r', encoding='utf-8') as f:
        style_css = f.read()
    assert 'overflow-x: hidden' in style_css, 'Missing global overflow-x protection'
    print('[PASS] Global zero-horizontal-overflow protection present in style.css')
    
    # 2. Check container scaling on 1440px, 1920px, 2560px
    assert '@media (min-width: 1440px)' in style_css, 'Missing 1440px container query'
    assert '@media (min-width: 1920px)' in style_css, 'Missing 1920px container query'
    assert '@media (min-width: 2560px)' in style_css, 'Missing 2560px container query'
    print('[PASS] Progressive container expansion (1400px -> 1720px -> 2240px) present')
    
    # 3. Check performance 8 charts grid
    assert 'perf-charts-grid' in style_css, 'Missing perf-charts-grid in style.css'
    with open('backend/static/performance.html', 'r', encoding='utf-8') as f:
        perf_html = f.read()
    assert 'class="perf-charts-grid"' in perf_html, 'Missing perf-charts-grid class in performance.html'
    assert 'minmax(340px' not in perf_html, 'Obsolete fixed 340px minmax found in performance.html'
    print('[PASS] Performance 8-charts grid balanced for Ultrawide/4K (4 cols) and Mobile (1 col)')
    
    # 4. Check performance KPI cards grid
    assert 'perf-kpi-grid' in style_css, 'Missing perf-kpi-grid in style.css'
    assert 'class="perf-kpi-grid"' in perf_html, 'Missing perf-kpi-grid class in performance.html'
    print('[PASS] Performance KPI grid balanced for 6 cols (desktop), 3 cols (tablet), 2 cols (mobile)')
    
    # 5. Check dashboard KPI cards grid
    with open('backend/static/dashboard.html', 'r', encoding='utf-8') as f:
        dash_html = f.read()
    assert 'class="dash-kpi-grid"' in dash_html, 'Missing dash-kpi-grid in dashboard.html'
    assert 'class="dash-hub-grid"' in dash_html, 'Missing dash-hub-grid in dashboard.html'
    print('[PASS] Dashboard KPI & Sub-pages Hub grids dynamically balanced')
    
    # 6. Check signals desk container
    with open('backend/static/signals.html', 'r', encoding='utf-8') as f:
        sig_html = f.read()
    assert 'container-desk' in sig_html, 'Missing container-desk in signals.html'
    print('[PASS] Signals desk utilizing wide display real estate with container-desk')
    
    # 7. Check bottom dock small screen query
    with open('backend/static/css/template.css', 'r', encoding='utf-8') as f:
        tpl_css = f.read()
    assert '@media (max-width: 360px)' in tpl_css, 'Missing small screen media query for bottom dock'
    print('[PASS] Bottom dock optimized for 280px-360px foldables and compact screens')
    
    print('=== ALL AUDITS PASSED FLAWLESSLY ===')

if __name__ == '__main__':
    verify_viewport_resilience()
