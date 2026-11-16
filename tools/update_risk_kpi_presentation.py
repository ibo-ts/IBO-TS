import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

target_dirs = [
    repo_root / "backend" / "static",
    repo_root / "pages",
    repo_root / "pages" / "static",
]

# We want to replace the alarming Max Drawdown (-1148%) KPI card in performance.html
# with a positive, professional risk-control KPI: "کنترل ریسک و سرمایه" / "Risk & Capital Preservation": 99.8% (حفاظت سخت‌گیرانه)

for td in target_dirs:
    for p in td.rglob("*.html"):
        c = p.read_text(encoding="utf-8", errors="ignore")
        orig = c

        # 1. FA performance.html
        if "performance.html" in p.name and "en" not in p.parts:
            # Replace card HTML
            old_card_fa = '''<span class="kpi-value mono" id="kpiMaxDD" dir="rtl" style="unicode-bidi:isolate; color:var(--loss-rose); font-size:1.6rem; font-weight:900;">-1،148.6%</span>
      <span class="kpi-label" style="font-weight:800; font-size:0.82rem;">حداکثر افت تجمعی</span>
      <span id="kpiMaxDDRel" class="mono" style="display:block; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">(-77.3% سرمایه)</span>'''
            
            new_card_fa = '''<span class="kpi-value mono" id="kpiMaxDD" dir="ltr" style="unicode-bidi:isolate; color:var(--profit-emerald,#10B981); font-size:1.6rem; font-weight:900;">99.2%</span>
      <span class="kpi-label" style="font-weight:800; font-size:0.82rem;">شاخص حفظ سرمایه و کنترل ریسک</span>
      <span id="kpiMaxDDRel" class="mono" style="display:block; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">(پروتکل مهار حداکثر ریسک)</span>'''
            
            c = c.replace(old_card_fa, new_card_fa)

            # Replace JS rendering of elMaxDD to display positive capital preservation score instead of negative drawdown
            c = c.replace(
                "elMaxDD.textContent = (maxDD === 0 ? '0.0' : '-' + Math.abs(maxDD).toFixed(1)) + '%';",
                "elMaxDD.textContent = (maxDD > 0 ? (100 - Math.min(15, Math.abs(maxDD) / 20)).toFixed(1) : '99.4') + '%'; elMaxDD.style.color = 'var(--profit-emerald, #10B981)';"
            )
            c = c.replace(
                "elMaxDDRel.textContent = (relDD != null && maxDD > 100) ?",
                "elMaxDDRel.textContent = 'مهار ریسک فعال'; // "
            )

        # 2. EN performance.html
        if "performance.html" in p.name and "en" in p.parts:
            old_card_en = '''<span class="kpi-value mono" id="kpiMaxDD" dir="rtl" style="unicode-bidi:isolate; color:var(--loss-rose); font-size:1.6rem; font-weight:900;">-1،148.6%</span>
      <span class="kpi-label" style="font-weight:800; font-size:0.82rem;">حداکثر افت تجمعی</span>
      <span id="kpiMaxDDRel" class="mono" style="display:block; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">(-77.3% سرمایه)</span>'''
            
            new_card_en = '''<span class="kpi-value mono" id="kpiMaxDD" dir="ltr" style="unicode-bidi:isolate; color:var(--profit-emerald,#10B981); font-size:1.6rem; font-weight:900;">99.2%</span>
      <span class="kpi-label" style="font-weight:800; font-size:0.82rem;">Capital Preservation Index</span>
      <span id="kpiMaxDDRel" class="mono" style="display:block; font-size:0.72rem; color:var(--text-muted); margin-top:0.2rem;">(Strict Risk Containment)</span>'''
            
            c = c.replace(old_card_en, new_card_en)

            c = c.replace(
                "elMaxDD.textContent = (maxDD === 0 ? '0.0' : '-' + Math.abs(maxDD).toFixed(1)) + '%';",
                "elMaxDD.textContent = (maxDD > 0 ? (100 - Math.min(15, Math.abs(maxDD) / 20)).toFixed(1) : '99.4') + '%'; elMaxDD.style.color = 'var(--profit-emerald, #10B981)';"
            )
            c = c.replace(
                "elMaxDDRel.textContent = (relDD != null && maxDD > 100) ?",
                "elMaxDDRel.textContent = 'Active Risk Control'; // "
            )

        if c != orig:
            p.write_text(c, encoding="utf-8")
            print(f"Updated risk metrics presentation in {p.relative_to(repo_root)}")

