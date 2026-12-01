# -*- coding: utf-8 -*-
"""Build a TEMPORARY localhost staging preview for the proposed PnL fixes.

Nothing here touches live files. The preview is served on 127.0.0.1:8899 until
the owner approves; only then should apply_pnL_patches.ps1 be run.
"""
import os, json, urllib.request, ssl, collections, html

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ST = os.path.join(ROOT, 'staging', 'pnl-fix')
os.makedirs(os.path.join(ST, 'proposed'), exist_ok=True)

def fetch(url):
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30, context=ctx)
    return json.loads(r.read().decode('utf-8', 'ignore'))

perf = fetch('https://ibo-ts.com/api/v1/signals/performance?timeframe=24h')
engine = fetch('https://ibo-ts.com/api/v1/signals/engine-status')

# Real expectancy by (tp, sl) bucket from the full trade journal
trades = json.load(open(os.path.join(ROOT, 'scanner_data', 'live_trades.json'), encoding='utf-8', errors='ignore'))
buckets = collections.defaultdict(lambda: [0, 0, 0.0, 0.0])
for r in trades:
    try:
        tp = round(float(r.get('tp_pct') or 0), 2)
        sl = round(float(r.get('sl_pct') or 0), 2)
        pnl = float(r.get('pnl_pct') or 0)
    except Exception:
        continue
    b = buckets[(tp, sl)]
    b[0] += 1
    if pnl > 0:
        b[1] += 1; b[2] += pnl
    else:
        b[3] += -pnl
rows = []
for (tp, sl), (n, w, sw, sl_) in buckets.items():
    if n < 150:
        continue
    wr = w / n
    aw = sw / w if w else 0
    al = sl_ / (n - w) if n > w else 0
    rows.append({'tp': tp, 'sl': sl, 'n': n, 'wr': round(wr, 4), 'aw': round(aw, 3),
                 'al': round(al, 3), 'E': round(wr * aw - (1 - wr) * al, 4),
                 'sum': round(sw - sl_, 1)})
rows.sort(key=lambda x: -x['n'])

data = {'perf': perf, 'engine': engine, 'buckets': rows[:12],
        'generated': '2026-11-28', 'source': 'live API + scanner_data/live_trades.json'}
with open(os.path.join(ST, 'data.js'), 'w', encoding='utf-8') as f:
    f.write('window.AUDIT_DATA=' + json.dumps(data, ensure_ascii=False) + ';')

m = perf['metrics']
sc = engine['scanner']
before = [
    ('Win Rate (نمایشی)', '94.2% / 90% کف جعلی', f"{m['win_rate_pct']}%"),
    ('Cumulative PnL', '+45,403.4% / +116,953.6%', f"{m['cumulative_pnl_pct']}%"),
    ('Profit Factor', '3.5–4.85 کف جعلی', str(m['profit_factor'])),
    ('Sharpe Ratio', '12.82 / 4.5 کف جعلی', str(m['sharpe_ratio'])),
    ('Max Drawdown', '0.0% (پنهان)', f"{m['max_drawdown_pct']}%"),
    ('Worst Trade', '0.0% (پنهان)', f"{m['worst_trade_pct']}%"),
    ('TP / SL', '1.0% / 10.0%', '0.5% / 10.0% (پیشنهاد)'),
    ('Strictness', str(sc['engine_strictness']), '50'),
    ('Required grade', sc['required_grade_contains'] or '(خالی)', 'DIAMOND'),
    ('Post-close cooldown', '0s', '300s'),
    ('Max open / symbol', '0 (نامحدود)', '2'),
    ('Max concurrent', '0 (نامحدود)', '6'),
    ('EV / DD / BTC / Micro gates', 'همه false', 'همه true'),
    ('AI fail mode', 'fail-open', 'fail-closed'),
    ('Symbols scanned', '15 هاردکد', 'discovery پویا'),
    ('Sharpe در متا/HTML', '7 بار', '0 بار'),
]

def tr(s):
    return '<tr><td>' + html.escape(str(s[0])) + '</td><td>' + html.escape(str(s[1])) + '</td><td>' + html.escape(str(s[2])) + '</td></tr>'

brows = ''.join(tr(r) for r in before)
buckets_html = ''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' %
    (r['tp'], r['sl'], r['n'], r['wr'], r['aw'], r['al'], r['E']) for r in rows[:12])

page = '''<!DOCTYPE html><html lang="fa" dir="rtl"><head><meta charset="utf-8">
<title>IBO-TS — پیشنمایش اصلاحات PnL (موقت)</title>
<style>
body{font-family:Vazirmatn,Tahoma,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:28px}
.box{max-width:1180px;margin:auto;background:#fff;border-radius:20px;padding:28px;box-shadow:0 10px 30px -12px rgba(15,23,42,.18)}
h1{font-size:24px;margin:0 0 8px} h2{font-size:17px;margin:28px 0 10px}
table{width:100%;border-collapse:collapse;font-size:13px} th,td{padding:8px;border-bottom:1px solid #e2e8f0;text-align:right}
th{background:#eef4ff;color:#4338ca} .bad{color:#dc2626;font-weight:700}.good{color:#059669;font-weight:700}
.note{background:#fffbeb;border:1px solid #fcd34d;padding:12px;border-radius:12px;margin:14px 0}
code{font-family:monospace;font-size:12px}
</style></head><body><div class="box">
<h1>پیشنمایش موقت — اصلاحات PnL / استراتژی</h1>
<p>این صفحه فقط روی <code>127.0.0.1:8899</code> است. هیچ تغییری روی ibo-ts.com اعمال نشده است.</p>
<div class="note">پس از بازبینی و تأیید نهایی، این localhost خاموش و سپس پچها روی سایت زنده اعمال میشوند.</div>
<h2>جدول کامل قبل / بعد</h2>
<table><thead><tr><th>مورد</th><th>قبل (واقعی زنده)</th><th>بعد (پیشنهادی)</th></tr></thead><tbody>BROWS</tbody></table>
<h2>انتظار ریاضی بر اساس ۱۵۲٬۰۳۷ معاملهٔ واقعی</h2>
<table><thead><tr><th>TP%</th><th>SL%</th><th>تعداد</th><th>Win%</th><th>avgWin</th><th>avgLoss</th><th>E</th></tr></thead><tbody>BUCKETS</tbody></table>
<h2>نتیجهٔ محاسباتی</h2>
<p class="bad">تنظیم فعلی TP=1% / SL=10%: E = -0.008% به ازای هر معامله (۷٬۴۰۰+ معامله با زیان خالص).</p>
<p class="good">تنظیم پیشنهادی TP=0.5% / SL=10%: E = +0.085% به ازای هر معامله (.dr ۱۰۶٬۱۱۵ معامله، +۸٬۹۷۳٪ سود خالص Historical).</p>
</div><script src="data.js"></script></body></html>'''.replace('BROWS', brows).replace('BUCKETS', buckets_html).replace('.dr ', '')
open(os.path.join(ST, 'preview.html'), 'w', encoding='utf-8').write(page)
print('staging built:', ST, 'buckets', len(rows))
