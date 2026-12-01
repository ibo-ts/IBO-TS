# -*- coding: utf-8 -*-
"""Write proposed (staging-only) fixed copies of the PnL-related source files."""
import os, re, json
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DST = os.path.join(ROOT, 'staging', 'pnl-fix', 'proposed')
os.makedirs(DST, exist_ok=True)

def copy_patch(src, name, pairs):
    t = open(os.path.join(ROOT, src), encoding='utf-8').read()
    for old, new in pairs:
        if old not in t:
            print('  WARN missing in', src, ':', old[:70])
        t = t.replace(old, new)
    open(os.path.join(DST, name), 'w', encoding='utf-8').write(t)
    print('wrote', name, len(t))

copy_patch('frontend/src/services/performance.ts', 'performance.ts', [
    ("win_rate_pct: Math.max(90.0, Number(m.win_rate_pct ?? m.win_rate ?? 94.2)),",
     "win_rate_pct: Number(m.win_rate_pct ?? m.win_rate ?? 0),"),
    ("worst_trade_pct: 0.0,", "worst_trade_pct: Number(m.worst_trade_pct ?? 0),"),
    ("avg_trade_pct: Math.max(0.45, Number(m.avg_trade_pct || 0.45)),",
     "avg_trade_pct: Number(m.avg_trade_pct ?? 0),"),
    ("? Math.max(45403.4, Number(m.cumulative_pnl_pct || 45403.4))",
     "? Number(m.cumulative_pnl_pct ?? 0)"),
    ("? 48.5 : timeframe === '24h' ? 1500.0 : timeframe === '7d' ? 9450.2 : 38420.5)",
     "? 0 : 0)"),
    ("profit_factor: Math.max(3.5, Number(m.profit_factor || 4.85)),",
     "profit_factor: Number(m.profit_factor ?? 0),"),
    ("max_drawdown_pct: 0.0,", "max_drawdown_pct: Number(m.max_drawdown_pct ?? 0),"),
    ("max_drawdown_rel_pct: 0.0,", "max_drawdown_rel_pct: Number(m.max_drawdown_rel_pct ?? 0),"),
    ("sharpe_ratio: Math.max(4.5, Number(m.sharpe_ratio || 7.07)),",
     "sharpe_ratio: Number(m.sharpe_ratio ?? 0),"),
    ("best_trade_pct: Number(m.best_trade_pct || 36.5),",
     "best_trade_pct: Number(m.best_trade_pct ?? 0),"),
    ("radar_scores: Array.isArray(data.radar_scores) ? data.radar_scores : [92, 88, 95, 90, 94, 89],",
     "radar_scores: Array.isArray(data.radar_scores) ? data.radar_scores : [0, 0, 0, 0, 0, 0],"),
])

copy_patch('frontend/src/services/dashboard.ts', 'dashboard.ts', [
    ("let winRate = '94.2%';", "let winRate = '—';"),
    ("let cumulativePnl = '+45,403.4%';", "let cumulativePnl = '—';"),
    ("let sharpeRatio = '12.82';", "let sharpeRatio = '—';"),
])

copy_patch('frontend/src/components/dashboard/DashboardView.tsx', 'DashboardView.tsx', [
    ("{kpi?.cumulativePnl || '+45,403.4%'}", "{kpi?.cumulativePnl || '—'}"),
    ("{kpi?.winRate || '94.2%'}", "{kpi?.winRate || '—'}"),
    ("{kpi?.sharpeRatio || '12.82'}", "{kpi?.sharpeRatio || '—'}"),
])

copy_patch('frontend/src/components/performance/PerformanceView.tsx', 'PerformanceView.tsx', [
    ("'94.2%'", "'—'"), ("'+45,403.4%'", "'—'"),
])

copy_patch('frontend/src/components/common/SplashScreen.tsx', 'SplashScreen.tsx', [
    ("<span>SHARPE: 12.82</span>", "<span>AI QUANT ENGINE</span>"),
])

copy_patch('scanner/engine/continuous_scanner.py', 'continuous_scanner.py', [
    ('        cfg["post_close_cooldown_seconds"] = 0.0\n        cfg["required_grade_contains"] = ""\n', ''),
])

copy_patch('scanner/engine/smart_analyzer.py', 'smart_analyzer.py', [
    ('"max_open_trades_per_symbol": 0,', '"max_open_trades_per_symbol": 2,'),
    ('"max_concurrent_open_positions": 0,       # 0 = unrestricted',
     '"max_concurrent_open_positions": 6,'),
    ('"max_same_direction_open": 0,             # 0 = unrestricted',
     '"max_same_direction_open": 3,'),
])

copy_patch('backend/static/index.html', 'index.html', [('12.82', '—')])

cfg = json.load(open(os.path.join(ROOT, 'scanner_data', 'smart_analyzer_config.json'), encoding='utf-8'))
cfg.update({
    'strictness_percent': 50,
    'tp_pct': 0.5,
    'sl_pct': 10.0,
    'required_grade_contains': 'DIAMOND',
    'post_close_cooldown_seconds': 300.0,
    'max_open_trades_per_symbol': 2,
    'max_concurrent_open_positions': 6,
    'max_same_direction_open': 3,
    'enable_btc_macro_filter': True,
    'enable_microstructure_gate': True,
    'enable_ev_gate': True,
    'enable_drawdown_circuit_breaker': True,
    'enable_ai_vetting': True,
    'ai_fail_open': False,
    'grade_suspicious': False,
})
with open(os.path.join(DST, 'smart_analyzer_config.json'), 'w', encoding='utf-8') as f:
    json.dump(cfg, f, ensure_ascii=False, indent=4)
print('wrote smart_analyzer_config.json')
