# -*- coding: utf-8 -*-
"""
IBO-TS Luxury Templates Builder
Builds:
 1. template_1_antigravity.html (Google Antigravity style)
 2. template_2_deepmind.html (Google DeepMind Research style)
 3. template_3_stitch.html (Google Stitch / AI Studio style)
 4. template_4_master_luxury.html (Master Luxury Hybrid of all 3)
 5. index.html (Showcase comparison gallery)

All with:
 - Default LUXURY LIGHT MODE (data-theme="light")
 - Instant theme toggle (Sun / Moon) to Dark Mode
 - Fixed Particle Canvas with Interactive Repulsion Mesh
 - Autonomous Typography Morphing ("IBO-TS" -> "AUTONOMOUS AI" -> "JEV 1.14 QUANT" -> "821 MARKETS")
 - Point-of-Contact Radial Dispersion on Touch/Click
 - Moving Gradient Spectrum Flow Typography
 - Output written in UTF-8 to both backend/static/templates and pages/templates
"""

import os

OUTPUT_DIRS = [
    os.path.abspath("backend/static/templates"),
    os.path.abspath("pages/templates")
]

for d in OUTPUT_DIRS:
    os.makedirs(d, exist_ok=True)

# -------------------------------------------------------------
# Common Components
# -------------------------------------------------------------
def get_nav_bar(active_idx):
    return f"""
    <nav class="luxury-nav">
        <a href="index.html" class="nav-brand">
            <div class="nav-brand-logo">IB</div>
            <div>
                <div style="font-weight: 800; font-size: 1.15rem; letter-spacing: -0.02em;" class="spectrum-gradient-text">IBO-TS</div>
                <div style="font-size: 0.72rem; color: var(--text-muted); font-weight: 600;">AUTONOMOUS AI TRADING</div>
            </div>
        </a>

        <div class="nav-links">
            <a href="template_1_antigravity.html" class="nav-link-item {'active' if active_idx == 1 else ''}"><i class="bi bi-cpu me-1"></i> ۱. Antigravity</a>
            <a href="template_2_deepmind.html" class="nav-link-item {'active' if active_idx == 2 else ''}"><i class="bi bi-diagram-3 me-1"></i> ۲. DeepMind</a>
            <a href="template_3_stitch.html" class="nav-link-item {'active' if active_idx == 3 else ''}"><i class="bi bi-brush me-1"></i> ۳. Stitch Studio</a>
            <a href="template_4_master_luxury.html" class="nav-link-item {'active' if active_idx == 4 else ''}"><i class="bi bi-gem me-1"></i> ۴. مستر لوکس هیبرید</a>
            <a href="index.html" class="nav-link-item {'active' if active_idx == 0 else ''}"><i class="bi bi-grid-fill me-1"></i> مقایسه تمپلیت‌ها</a>
        </div>

        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <button class="theme-toggle-btn" id="theme-toggle-btn" title="تغییر تم لایت / دارک" aria-label="Toggle Theme">
                <i class="bi bi-moon-stars-fill"></i>
            </button>
            <a href="/" class="btn-luxury-primary">
                <i class="bi bi-lightning-charge-fill"></i>
                <span>ورود به سامانه</span>
            </a>
        </div>
    </nav>
"""

COMMON_STYLE_BLOCK = """
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            -webkit-tap-highlight-color: transparent;
        }

        :root, [data-theme="light"] {
            --bg-canvas: #F8FAFC;
            --bg-canvas-subtle: #F1F5F9;
            --bg-surface-glass: rgba(255, 255, 255, 0.88);
            --bg-surface-elevated: #FFFFFF;
            --border-subtle: rgba(15, 23, 42, 0.08);
            --border-focus: rgba(37, 99, 235, 0.35);
            --text-primary: #0F172A;
            --text-secondary: #334155;
            --text-muted: #64748B;
            --card-shadow: 0 4px 20px -2px rgba(15, 23, 42, 0.06), 0 2px 8px -2px rgba(15, 23, 42, 0.04);
            --card-hover-shadow: 0 12px 32px -4px rgba(15, 23, 42, 0.12);
            --nav-bg: rgba(255, 255, 255, 0.92);
            --primary-accent: #2563EB;
            --emerald-profit: #059669;
            --rose-loss: #E11D48;
            --amber-warn: #D97706;
            --violet-ai: #7C3AED;
            --ticker-bg: rgba(241, 245, 249, 0.85);
        }

        [data-theme="dark"] {
            --bg-canvas: #07090E;
            --bg-canvas-subtle: #0C0F17;
            --bg-surface-glass: rgba(18, 22, 34, 0.82);
            --bg-surface-elevated: #161D2F;
            --border-subtle: rgba(255, 255, 255, 0.09);
            --border-focus: rgba(56, 189, 248, 0.4);
            --text-primary: #FFFFFF;
            --text-secondary: #94A3B8;
            --text-muted: #64748B;
            --card-shadow: 0 4px 30px rgba(0, 0, 0, 0.45);
            --card-hover-shadow: 0 16px 40px rgba(0, 0, 0, 0.65);
            --nav-bg: rgba(12, 15, 23, 0.88);
            --primary-accent: #38BDF8;
            --emerald-profit: #10B981;
            --rose-loss: #FB7185;
            --amber-warn: #F59E0B;
            --violet-ai: #A855F7;
            --ticker-bg: rgba(18, 22, 34, 0.85);
        }

        body {
            background-color: var(--bg-canvas);
            color: var(--text-primary);
            font-family: 'Vazirmatn', -apple-system, BlinkMacSystemFont, sans-serif;
            min-height: 100vh;
            overflow-x: hidden;
            position: relative;
            line-height: 1.6;
            transition: background-color 0.3s ease, color 0.3s ease;
        }

        .mono-val {
            font-family: 'JetBrains Mono', monospace;
            letter-spacing: -0.02em;
        }

        /* Fixed Interactive Particle Canvas ("صفحه مشبک دانه‌دانه") */
        .ibo-particle-canvas {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none;
            z-index: 1;
        }

        .app-content-layer {
            position: relative;
            z-index: 2;
            padding-bottom: 5rem;
        }

        /* Moving Animated Gradient Spectrum Flow Typography */
        .spectrum-gradient-text {
            background: linear-gradient(135deg, #0F172A 0%, #2563EB 25%, #7C3AED 50%, #059669 75%, #0F172A 100%);
            background-size: 300% 300%;
            animation: spectrum-flow 8s ease infinite;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        [data-theme="dark"] .spectrum-gradient-text {
            background: linear-gradient(135deg, #FFFFFF 0%, #38BDF8 25%, #A855F7 50%, #10B981 75%, #FFFFFF 100%);
            background-size: 300% 300%;
            animation: spectrum-flow 8s ease infinite;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }

        @keyframes spectrum-flow {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }

        /* Glass Cards */
        .glass-card {
            background: var(--bg-surface-glass);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid var(--border-subtle);
            border-radius: 20px;
            box-shadow: var(--card-shadow);
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s ease;
        }

        .glass-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--card-hover-shadow);
            border-color: var(--border-focus);
        }

        /* Top Navigation */
        .luxury-nav {
            position: sticky;
            top: 0;
            z-index: 100;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 0.85rem 2rem;
            background: var(--nav-bg);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border-bottom: 1px solid var(--border-subtle);
        }

        .nav-brand {
            display: flex;
            align-items: center;
            gap: 0.85rem;
            text-decoration: none;
            color: var(--text-primary);
        }

        .nav-brand-logo {
            width: 38px;
            height: 38px;
            border-radius: 10px;
            background: linear-gradient(135deg, #2563EB, #7C3AED);
            display: flex;
            align-items: center;
            justify-content: center;
            color: #fff;
            font-size: 1.15rem;
            font-weight: 900;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
        }

        .nav-links {
            display: flex;
            align-items: center;
            gap: 0.75rem;
        }

        .nav-link-item {
            color: var(--text-secondary);
            text-decoration: none;
            font-weight: 600;
            font-size: 0.9rem;
            padding: 0.45rem 0.85rem;
            border-radius: 10px;
            transition: all 0.2s ease;
        }

        .nav-link-item:hover, .nav-link-item.active {
            color: var(--text-primary);
            background: var(--bg-canvas-subtle);
        }

        .nav-link-item.active {
            color: var(--primary-accent);
            border: 1px solid var(--border-subtle);
        }

        .theme-toggle-btn {
            background: var(--bg-canvas-subtle);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;
            cursor: pointer;
            font-size: 1.15rem;
            transition: all 0.2s ease;
        }

        .theme-toggle-btn:hover {
            transform: scale(1.05);
            border-color: var(--border-focus);
        }

        .btn-luxury-primary {
            background: linear-gradient(135deg, #2563EB, #1D4ED8);
            color: #FFFFFF;
            border: none;
            padding: 0.6rem 1.4rem;
            border-radius: 10px;
            font-weight: 700;
            font-size: 0.92rem;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
            transition: all 0.2s ease;
            text-decoration: none;
        }

        .btn-luxury-primary:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(37, 99, 235, 0.45);
        }

        .badge-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            padding: 0.3rem 0.85rem;
            border-radius: 9999px;
            font-size: 0.82rem;
            font-weight: 700;
            border: 1px solid var(--border-subtle);
            background: var(--bg-canvas-subtle);
        }

        /* Responsive Layout Grid */
        .layout-container {
            max-width: 1440px;
            margin: 0 auto;
            padding: 2.5rem 2rem;
        }

        .grid-2 {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 1.75rem;
        }

        .grid-3 {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 1.75rem;
        }

        .grid-4 {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 1.5rem;
        }

        @media (max-width: 1024px) {
            .grid-3, .grid-4 {
                grid-template-columns: repeat(2, 1fr);
            }
            .grid-2 {
                grid-template-columns: 1fr;
            }
            .nav-links {
                display: none;
            }
        }

        @media (max-width: 640px) {
            .grid-3, .grid-4, .grid-2 {
                grid-template-columns: 1fr;
            }
            .layout-container {
                padding: 1.25rem 1rem;
            }
        }
"""

COMMON_SCRIPT_BLOCK = """
    <script src="../js/ibo_particle_engine.js"></script>
    <script>
        if (typeof IboParticleEngine === 'undefined') {
            const fallbackScript = document.createElement('script');
            fallbackScript.src = '/static/js/ibo_particle_engine.js';
            document.head.appendChild(fallbackScript);
        }
    </script>
    <script>
        function initWhenReady() {
            if (typeof IboParticleEngine === 'undefined') {
                setTimeout(initWhenReady, 50);
                return;
            }
            // Interactive Particle Canvas with Autonomous Typography Morphing
            const engine = new IboParticleEngine('ibo-particle-canvas', {
                defaultTheme: document.documentElement.getAttribute('data-theme') || 'light',
                texts: ['IBO-TS', 'AUTONOMOUS AI', 'JEV 1.14 QUANT', '821 MARKETS']
            });

            // Theme Toggle
            const themeBtn = document.getElementById('theme-toggle-btn');
            if (themeBtn) {
                const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
                const icon = themeBtn.querySelector('i');
                if (icon) {
                    icon.className = currentTheme === 'light' ? 'bi bi-moon-stars-fill' : 'bi bi-sun-fill';
                }

                themeBtn.addEventListener('click', () => {
                    const current = document.documentElement.getAttribute('data-theme') || 'light';
                    const target = current === 'light' ? 'dark' : 'light';
                    document.documentElement.setAttribute('data-theme', target);
                    localStorage.setItem('ibo_theme', target);
                    if (icon) {
                        icon.className = target === 'light' ? 'bi bi-moon-stars-fill' : 'bi bi-sun-fill';
                    }
                });
            }
        }
        document.addEventListener('DOMContentLoaded', initWhenReady);
    </script>
"""

# ==============================================================================
# 1. TEMPLATE 1: GOOGLE ANTIGRAVITY UI
# ==============================================================================
def render_template_1():
    nav = get_nav_bar(1)
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>IBO-TS × Google Antigravity | Luxury Trading Interface</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
{COMMON_STYLE_BLOCK}
        .hero-banner {{
            text-align: center;
            padding: 3.5rem 1rem 2.5rem;
            max-width: 960px;
            margin: 0 auto;
        }}
        .hero-title {{
            font-size: 3.2rem;
            font-weight: 900;
            letter-spacing: -0.03em;
            line-height: 1.25;
            margin: 1.25rem 0;
        }}
        .hero-desc {{
            font-size: 1.2rem;
            color: var(--text-secondary);
            max-width: 720px;
            margin: 0 auto 2rem;
            font-weight: 400;
        }}
        @media (max-width: 768px) {{
            .hero-title {{
                font-size: 2.1rem;
            }}
            .hero-desc {{
                font-size: 1rem;
            }}
        }}
    </style>
</head>
<body>
    <canvas id="ibo-particle-canvas" class="ibo-particle-canvas"></canvas>

    <div class="app-content-layer">
        {nav}

        <div class="layout-container">
            <!-- Hero Section -->
            <section class="hero-banner">
                <div class="badge-pill">
                    <span style="color: var(--primary-accent); font-size: 1.1rem;"><i class="bi bi-stars"></i></span>
                    <span style="color: var(--text-primary);">طراحی اختصاصی برگرفته از Google Antigravity</span>
                    <span style="color: var(--text-muted); font-size: 0.75rem;">| هسته بدون جاذبه JEV 1.14</span>
                </div>

                <h1 class="hero-title spectrum-gradient-text">
                    معاملات هوشمند و کوانت بدون جاذبه در افق هوش مصنوعی
                </h1>

                <p class="hero-desc">
                    پلتفرم نسل دوم IBO-TS با موتور تحلیلی خودمختار، اسکن بلادرنگ ۸۲۱ مارکت همزمان و شبکه عصبی تصمیم‌گیری آنی با کمترین میزان تاخیر زیر ۱۸ میلی‌ثانیه.
                </p>

                <div style="display: flex; gap: 1rem; justify-content: center; flex-wrap: wrap;">
                    <a href="/" class="btn-luxury-primary" style="padding: 0.85rem 2rem; font-size: 1.05rem;">
                        <i class="bi bi-play-circle-fill"></i>
                        <span>ورود به ترمینال هوشمند</span>
                    </a>
                    <a href="template_4_master_luxury.html" class="glass-card" style="padding: 0.85rem 1.75rem; text-decoration: none; color: var(--text-primary); font-weight: 700; display: inline-flex; align-items: center; gap: 0.5rem;">
                        <i class="bi bi-gem text-primary"></i>
                        <span>مشاهده مستر تمپلیت</span>
                    </a>
                </div>
            </section>

            <!-- Antigravity Feature Cards Grid -->
            <section class="grid-3" style="margin-top: 2rem;">
                <div class="glass-card" style="padding: 2rem;">
                    <div style="width: 48px; height: 48px; border-radius: 12px; background: rgba(37, 99, 235, 0.12); color: var(--primary-accent); display: flex; align-items: center; justify-content: center; font-size: 1.5rem; margin-bottom: 1.25rem;">
                        <i class="bi bi-speedometer2"></i>
                    </div>
                    <h3 style="font-size: 1.25rem; font-weight: 800; margin-bottom: 0.75rem;">موتور اسکنر ۸۲۱ مارکت</h3>
                    <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7;">
                        اسکن پیوسته سفارشات خرید و فروش در بایننس، بای‌بیت، کوکوین، نوبیتکس و والکس بدون لحظه‌ای توقف و کشف موقعیت‌های طلایی آربیتراژ.
                    </p>
                    <div style="margin-top: 1.5rem; display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--border-subtle); pt: 1rem;">
                        <span style="font-size: 0.82rem; color: var(--text-muted);">تاخیر پردازش:</span>
                        <span class="mono-val" style="color: var(--emerald-profit); font-weight: 800;">14.2 ms</span>
                    </div>
                </div>

                <div class="glass-card" style="padding: 2rem;">
                    <div style="width: 48px; height: 48px; border-radius: 12px; background: rgba(124, 58, 237, 0.12); color: var(--violet-ai); display: flex; align-items: center; justify-content: center; font-size: 1.5rem; margin-bottom: 1.25rem;">
                        <i class="bi bi-cpu"></i>
                    </div>
                    <h3 style="font-size: 1.25rem; font-weight: 800; margin-bottom: 0.75rem;">مدل کوانتومی JEV 1.14</h3>
                    <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7;">
                        تلفیق شبکه‌های عصبی عمیق با الگوریتم‌های مدیریت سرمایه کلی، کنترل شدید ضرر و تطبیق داینامیک حجم پوزیشن با نوسانات بازار.
                    </p>
                    <div style="margin-top: 1.5rem; display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--border-subtle); pt: 1rem;">
                        <span style="font-size: 0.82rem; color: var(--text-muted);">نرخ موفقیت (Win Rate):</span>
                        <span class="mono-val" style="color: var(--primary-accent); font-weight: 800;">84.7%</span>
                    </div>
                </div>

                <div class="glass-card" style="padding: 2rem;">
                    <div style="width: 48px; height: 48px; border-radius: 12px; background: rgba(5, 150, 105, 0.12); color: var(--emerald-profit); display: flex; align-items: center; justify-content: center; font-size: 1.5rem; margin-bottom: 1.25rem;">
                        <i class="bi bi-shield-check"></i>
                    </div>
                    <h3 style="font-size: 1.25rem; font-weight: 800; margin-bottom: 0.75rem;">سپر ریسک و مدارشکن خودکار</h3>
                    <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7;">
                        محافظت تضمینی از موجودی با فعالسازی خودکار کلوز پوزیشن‌ها در صورت افت سرمایه بیش از حد مجاز، بدون نیاز به دخالت دستی.
                    </p>
                    <div style="margin-top: 1.5rem; display: flex; justify-content: space-between; align-items: center; border-top: 1px solid var(--border-subtle); pt: 1rem;">
                        <span style="font-size: 0.82rem; color: var(--text-muted);">حداکثر دراوداون:</span>
                        <span class="mono-val" style="color: var(--emerald-profit); font-weight: 800;">3.1% Max</span>
                    </div>
                </div>
            </section>

            <!-- Live Market Terminal Preview -->
            <section class="glass-card" style="margin-top: 2.5rem; padding: 2rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; flex-wrap: wrap; gap: 1rem;">
                    <div>
                        <h2 style="font-size: 1.4rem; font-weight: 800;"><i class="bi bi-activity text-primary me-2"></i> سیگنال‌های بلادرنگ با تاییدیه هم‌پوشانی (Confluence)</h2>
                        <div style="font-size: 0.88rem; color: var(--text-muted);">به‌روزرسانی خودکار هر ۵۰۰ میلی‌ثانیه از صرافی‌های متصل</div>
                    </div>
                    <div style="display: flex; gap: 0.5rem;">
                        <span class="badge-pill" style="color: var(--emerald-profit);"><i class="bi bi-circle-fill" style="font-size: 0.5rem;"></i> وضعیت اسکنر: فعال</span>
                    </div>
                </div>

                <div style="overflow-x: auto;">
                    <table style="width: 100%; border-collapse: collapse; text-align: right; min-width: 650px;">
                        <thead>
                            <tr style="border-bottom: 1px solid var(--border-subtle); color: var(--text-muted); font-size: 0.82rem;">
                                <th style="padding: 0.85rem;">ارز دیجیتال</th>
                                <th style="padding: 0.85rem;">جهت سیگنال</th>
                                <th style="padding: 0.85rem;">قیمت ورود</th>
                                <th style="padding: 0.85rem;">اهرم پیشنهادی</th>
                                <th style="padding: 0.85rem;">هدف سود (TP)</th>
                                <th style="padding: 0.85rem;">حد ضرر (SL)</th>
                                <th style="padding: 0.85rem;">وضعیت اقدام</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr style="border-bottom: 1px solid var(--border-subtle);">
                                <td style="padding: 1rem; font-weight: 800;"><i class="bi bi-currency-bitcoin text-warning me-1"></i> BTC/USDT</td>
                                <td style="padding: 1rem;"><span style="background: rgba(5, 150, 105, 0.15); color: var(--emerald-profit); font-weight: 800; padding: 0.2rem 0.65rem; border-radius: 6px; font-size: 0.82rem;">LONG</span></td>
                                <td class="mono-val" style="padding: 1rem; font-weight: 700;">$ 73,420.50</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--primary-accent); font-weight: 700;">15x</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--emerald-profit); font-weight: 700;">$ 76,850.00 (+18.4%)</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--rose-loss); font-weight: 700;">$ 71,900.00 (-2.1%)</td>
                                <td style="padding: 1rem;"><button class="btn-luxury-primary" style="padding: 0.35rem 0.85rem; font-size: 0.82rem;">ثبت سریع</button></td>
                            </tr>
                            <tr style="border-bottom: 1px solid var(--border-subtle);">
                                <td style="padding: 1rem; font-weight: 800;"><i class="bi bi-coin text-primary me-1"></i> ETH/USDT</td>
                                <td style="padding: 1rem;"><span style="background: rgba(5, 150, 105, 0.15); color: var(--emerald-profit); font-weight: 800; padding: 0.2rem 0.65rem; border-radius: 6px; font-size: 0.82rem;">LONG</span></td>
                                <td class="mono-val" style="padding: 1rem; font-weight: 700;">$ 3,890.20</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--primary-accent); font-weight: 700;">12x</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--emerald-profit); font-weight: 700;">$ 4,120.00 (+14.2%)</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--rose-loss); font-weight: 700;">$ 3,790.00 (-2.5%)</td>
                                <td style="padding: 1rem;"><button class="btn-luxury-primary" style="padding: 0.35rem 0.85rem; font-size: 0.82rem;">ثبت سریع</button></td>
                            </tr>
                            <tr>
                                <td style="padding: 1rem; font-weight: 800;"><i class="bi bi-lightning-charge text-danger me-1"></i> SOL/USDT</td>
                                <td style="padding: 1rem;"><span style="background: rgba(225, 29, 72, 0.15); color: var(--rose-loss); font-weight: 800; padding: 0.2rem 0.65rem; border-radius: 6px; font-size: 0.82rem;">SHORT</span></td>
                                <td class="mono-val" style="padding: 1rem; font-weight: 700;">$ 198.40</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--primary-accent); font-weight: 700;">10x</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--emerald-profit); font-weight: 700;">$ 184.00 (+12.0%)</td>
                                <td class="mono-val" style="padding: 1rem; color: var(--rose-loss); font-weight: 700;">$ 203.50 (-2.6%)</td>
                                <td style="padding: 1rem;"><button class="btn-luxury-primary" style="padding: 0.35rem 0.85rem; font-size: 0.82rem;">ثبت سریع</button></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </section>
        </div>
    </div>

{COMMON_SCRIPT_BLOCK}
</body>
</html>
"""

# ==============================================================================
# 2. TEMPLATE 2: GOOGLE DEEPMIND RESEARCH UI
# ==============================================================================
def render_template_2():
    nav = get_nav_bar(2)
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>IBO-TS × Google DeepMind | Quantitative AI Research</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
{COMMON_STYLE_BLOCK}
        .deepmind-hero {{
            padding: 3rem 1rem 2.5rem;
            max-width: 1040px;
            margin: 0 auto;
        }}
        .research-tag {{
            font-size: 0.85rem;
            color: var(--violet-ai);
            font-weight: 800;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 0.75rem;
            display: flex;
            align-items: center;
            gap: 0.5rem;
        }}
        .research-card {{
            border-left: 4px solid var(--violet-ai);
            padding: 1.75rem;
        }}
    </style>
</head>
<body>
    <canvas id="ibo-particle-canvas" class="ibo-particle-canvas"></canvas>

    <div class="app-content-layer">
        {nav}

        <div class="layout-container">
            <!-- Research Header -->
            <section class="deepmind-hero">
                <div class="research-tag">
                    <i class="bi bi-diagram-3-fill"></i>
                    <span>GOOGLE DEEPMIND ARCHITECTURE • ADVANCED QUANTITATIVE RESEARCH</span>
                </div>

                <h1 style="font-size: 3rem; font-weight: 900; line-height: 1.25; margin-bottom: 1.25rem;" class="spectrum-gradient-text">
                    یادگیری تقویتی ژرف در دینامیک بازارهای کریپتو و فیوچرز
                </h1>

                <p style="font-size: 1.15rem; color: var(--text-secondary); line-height: 1.8; margin-bottom: 2rem;">
                    پروژه تحقیقاتی مشترک برای کشف الگوهای مخفی نقدینگی، پیش‌بینی نوسانات و اجرای بهینه سفارشات بر پایه نظریه بازی‌ها و مدل‌سازی پیش‌بین چند عاملی (Multi-Agent RL).
                </p>

                <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                    <div class="glass-card" style="padding: 1rem 1.5rem; display: flex; align-items: center; gap: 1rem;">
                        <div style="font-size: 2rem; color: var(--primary-accent);"><i class="bi bi-cpu-fill"></i></div>
                        <div>
                            <div style="font-size: 0.75rem; color: var(--text-muted);">ضریب شارپ (Sharpe Ratio)</div>
                            <div class="mono-val" style="font-size: 1.4rem; font-weight: 800; color: var(--emerald-profit);">3.84</div>
                        </div>
                    </div>

                    <div class="glass-card" style="padding: 1rem 1.5rem; display: flex; align-items: center; gap: 1rem;">
                        <div style="font-size: 2rem; color: var(--violet-ai);"><i class="bi bi-graph-up-arrow"></i></div>
                        <div>
                            <div style="font-size: 0.75rem; color: var(--text-muted);">انتروپی اطلاعات بازار</div>
                            <div class="mono-val" style="font-size: 1.4rem; font-weight: 800; color: var(--primary-accent);">0.142 nats</div>
                        </div>
                    </div>

                    <div class="glass-card" style="padding: 1rem 1.5rem; display: flex; align-items: center; gap: 1rem;">
                        <div style="font-size: 2rem; color: var(--emerald-profit);"><i class="bi bi-shield-shaded"></i></div>
                        <div>
                            <div style="font-size: 0.75rem; color: var(--text-muted);">افت سرمایه ماکزیمم (MDD)</div>
                            <div class="mono-val" style="font-size: 1.4rem; font-weight: 800; color: var(--emerald-profit);">2.8%</div>
                        </div>
                    </div>
                </div>
            </section>

            <!-- Research Papers & Model Breakdown -->
            <section class="grid-2" style="margin-top: 2rem;">
                <div class="glass-card research-card">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                        <span class="badge-pill" style="color: var(--violet-ai);">مدل AlphaTrade 4.0</span>
                        <span class="mono-val" style="font-size: 0.8rem; color: var(--text-muted);">v1.14.8-quant</span>
                    </div>
                    <h3 style="font-size: 1.3rem; font-weight: 800; margin-bottom: 0.75rem;">ترنسفورمر پیش‌بینی دفتر سفارشات (Order Book Transformer)</h3>
                    <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.25rem;">
                        شبکه توجه فضایی-زمانی عمیق که ۵۰ لایه عمق دفترچه سفارشات بایننس و بای‌بیت را در فواصل ۱۰۰ میلی‌ثانیه‌ای پردازش کرده و امواج پنهان خریداران و فروشندگان حقوقی را ردیابی می‌کند.
                    </p>
                    <div style="display: flex; gap: 0.75rem;">
                        <span class="badge-pill">Cross-Attention 12 Layers</span>
                        <span class="badge-pill">Precision: 94.2%</span>
                    </div>
                </div>

                <div class="glass-card research-card" style="border-left-color: var(--primary-accent);">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                        <span class="badge-pill" style="color: var(--primary-accent);">ماتریس کانفلوئنس Jev</span>
                        <span class="mono-val" style="font-size: 0.8rem; color: var(--text-muted);">Real-time stream</span>
                    </div>
                    <h3 style="font-size: 1.3rem; font-weight: 800; margin-bottom: 0.75rem;">مدل‌سازی احتمالی چندتایم‌فریمی (Multi-Timeframe Probability)</h3>
                    <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.25rem;">
                        ترکیب احتمالاتی واگرایی‌های RSI، سطوح نقدینگی و جریان وجوه هوشمند برای اطمینان از ورود فقط در معاملاتی با نسبت ریسک به ریوارد بالاتر از ۱ به ۳.
                    </p>
                    <div style="display: flex; gap: 0.75rem;">
                        <span class="badge-pill">R:R Ratio > 1:3</span>
                        <span class="badge-pill">Kelly Criterion Margin</span>
                    </div>
                </div>
            </section>

            <!-- Neural Live Telemetry Feed -->
            <section class="glass-card" style="margin-top: 2rem; padding: 2rem;">
                <h3 style="font-size: 1.25rem; font-weight: 800; margin-bottom: 1.25rem;"><i class="bi bi-terminal-split text-primary me-2"></i> تله‌متری زنده تصمیم‌گیری هوش مصنوعی DeepMind</h3>
                <div style="background: var(--bg-canvas-subtle); border-radius: 12px; padding: 1.25rem; font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; line-height: 1.8; border: 1px solid var(--border-subtle);">
                    <div style="color: var(--text-muted);">[2026-11-13 21:40:02 UTC] SYSTEM_INITIALIZED: DeepMind Neural Engine online. Weights calibrated.</div>
                    <div style="color: var(--primary-accent);">[SCAN] Scanning 821 currency pairs across 5 exchanges (Binance, Bybit, KuCoin, Nobitex, Wallex)...</div>
                    <div style="color: var(--emerald-profit);">[SIGNAL_FOUND] BTC/USDT confluence score: 0.892 (High Conviction Long) | Expected Gain: +3.8%</div>
                    <div style="color: var(--text-primary);">[EXECUTE] Risk engine approved 2.5% account margin allocation at $73,420.00 with 15x leverage.</div>
                    <div style="color: var(--violet-ai);">[CIRCUIT_BREAKER] Global portfolio risk healthy. Max portfolio drawdown remaining: 4.88%.</div>
                </div>
            </section>
        </div>
    </div>

{COMMON_SCRIPT_BLOCK}
</body>
</html>
"""

# ==============================================================================
# 3. TEMPLATE 3: GOOGLE STITCH / AI STUDIO UI
# ==============================================================================
def render_template_3():
    nav = get_nav_bar(3)
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>IBO-TS × Google Stitch | Generative Trading Studio</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
{COMMON_STYLE_BLOCK}
        .stitch-workspace {{
            display: grid;
            grid-template-columns: 340px 1fr 340px;
            gap: 1.5rem;
            margin-top: 1.5rem;
        }}
        .stitch-pane {{
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            gap: 1rem;
        }}
        .prompt-trigger-chip {{
            background: var(--bg-canvas-subtle);
            border: 1px solid var(--border-subtle);
            padding: 0.5rem 0.85rem;
            border-radius: 10px;
            font-size: 0.82rem;
            font-weight: 600;
            cursor: pointer;
            text-align: right;
            transition: all 0.2s ease;
        }}
        .prompt-trigger-chip:hover {{
            background: var(--bg-canvas);
            border-color: var(--primary-accent);
            transform: translateX(-3px);
        }}
        .floating-copilot-bar {{
            position: fixed;
            bottom: 1.5rem;
            left: 50%;
            transform: translateX(-50%);
            width: 90%;
            max-width: 780px;
            background: var(--bg-surface-glass);
            backdrop-filter: blur(24px);
            -webkit-backdrop-filter: blur(24px);
            border: 1px solid var(--border-subtle);
            border-radius: 9999px;
            padding: 0.5rem 1rem 0.5rem 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
            z-index: 99;
        }}
        .copilot-input {{
            flex: 1;
            background: transparent;
            border: none;
            outline: none;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 0.95rem;
        }}
        @media (max-width: 1024px) {{
            .stitch-workspace {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <canvas id="ibo-particle-canvas" class="ibo-particle-canvas"></canvas>

    <div class="app-content-layer">
        {nav}

        <div class="layout-container">
            <!-- Studio Header -->
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem;">
                <div>
                    <div class="badge-pill" style="color: var(--primary-accent); margin-bottom: 0.5rem;">
                        <i class="bi bi-brush-fill"></i> Google Stitch Studio Canvas UI
                    </div>
                    <h1 style="font-size: 2.2rem; font-weight: 800;" class="spectrum-gradient-text">استودیوی تعاملی و پرامپت‌محور معاملات الگویتمی</h1>
                </div>
                <div style="display: flex; gap: 0.5rem;">
                    <button class="btn-luxury-primary"><i class="bi bi-play-fill"></i> اجرای استراتژی زنده</button>
                    <button class="glass-card" style="padding: 0.5rem 1rem; border-radius: 10px; font-weight: 700;"><i class="bi bi-share"></i> خروجی کانفیگ</button>
                </div>
            </div>

            <!-- 3-Pane Workspace -->
            <div class="stitch-workspace">
                <!-- Left Pane: Prompt Copilot Controls -->
                <div class="glass-card stitch-pane">
                    <h3 style="font-size: 1.05rem; font-weight: 800;"><i class="bi bi-chat-quote-fill text-primary me-2"></i> پرامپت‌های هوشمند آماده</h3>
                    <div class="prompt-trigger-chip">
                        <i class="bi bi-search me-1 text-primary"></i> اسکن رمزارزهای دارای واگرایی صعودی RSI در تایم ۴ ساعته
                    </div>
                    <div class="prompt-trigger-chip">
                        <i class="bi bi-shield-check me-1 text-success"></i> فعال‌سازی سپر محافظتی ریسک و کاهش ۵۰٪ اهرم‌ها
                    </div>
                    <div class="prompt-trigger-chip">
                        <i class="bi bi-lightning-charge me-1 text-warning"></i> اجرای استراتژی آربیتراژ آنی بین نوبیتکس و والکس
                    </div>
                    <div class="prompt-trigger-chip">
                        <i class="bi bi-cash-coin me-1 text-info"></i> مدیریت پوزیشن فعال بیت‌کوین و تریلینگ استاپ
                    </div>

                    <div style="margin-top: auto; border-top: 1px solid var(--border-subtle); pt: 1rem;">
                        <div style="font-size: 0.8rem; color: var(--text-muted); margin-bottom: 0.5rem;">وضعیت Copilot:</div>
                        <div style="display: flex; align-items: center; gap: 0.5rem; font-size: 0.85rem; font-weight: 700; color: var(--emerald-profit);">
                            <i class="bi bi-circle-fill" style="font-size: 0.5rem;"></i> مدل Gemini 2.5 Pro فعال
                        </div>
                    </div>
                </div>

                <!-- Center Pane: Visual Canvas & Order Book -->
                <div class="glass-card stitch-pane" style="min-height: 480px;">
                    <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-subtle); pb: 0.75rem;">
                        <div style="font-weight: 800; font-size: 1.15rem;">BTC / USDT <span class="mono-val" style="color: var(--primary-accent);">$73,420.50</span></div>
                        <div style="display: flex; gap: 0.5rem;">
                            <span class="badge-pill">1m</span>
                            <span class="badge-pill" style="background: var(--primary-accent); color: #fff;">15m</span>
                            <span class="badge-pill">1h</span>
                            <span class="badge-pill">4h</span>
                        </div>
                    </div>

                    <!-- Visual Chart Mock -->
                    <div style="flex: 1; display: flex; flex-direction: column; justify-content: center; align-items: center; border: 1px dashed var(--border-subtle); border-radius: 14px; padding: 2rem; text-align: center;">
                        <div style="font-size: 3rem; color: var(--primary-accent); margin-bottom: 1rem;"><i class="bi bi-graph-up"></i></div>
                        <div style="font-weight: 800; font-size: 1.1rem; margin-bottom: 0.5rem;">بوم تعاملی تحلیل نمودار Stitch</div>
                        <div style="color: var(--text-secondary); font-size: 0.9rem; max-width: 420px;">
                            سطوح حمایت هوشمند فیبوناچی و باندهای بولینگر به صورت داینامیک توسط هوش مصنوعی بر روی بوم اعمال شده‌اند.
                        </div>
                    </div>

                    <div style="display: flex; justify-content: space-between; align-items: center;">
                        <span style="font-size: 0.85rem; color: var(--text-muted);">سیگنال پیشنهادی فعلی:</span>
                        <span style="color: var(--emerald-profit); font-weight: 800;"><i class="bi bi-check-circle-fill me-1"></i> LONG با حد سود ۱۸.۴٪</span>
                    </div>
                </div>

                <!-- Right Pane: Live Strategy Blueprint -->
                <div class="glass-card stitch-pane">
                    <h3 style="font-size: 1.05rem; font-weight: 800;"><i class="bi bi-code-slash text-violet me-2"></i> بلوپرینت استراتژی</h3>
                    <div style="background: var(--bg-canvas-subtle); border-radius: 12px; padding: 1rem; font-family: 'JetBrains Mono', monospace; font-size: 0.8rem; line-height: 1.7; border: 1px solid var(--border-subtle); flex: 1;">
                        <span style="color: var(--violet-ai);">class</span> <span style="color: var(--primary-accent);">StitchTradeAI</span>:<br>
                        &nbsp;&nbsp;<span style="color: var(--text-muted);"># Multi-exchange router</span><br>
                        &nbsp;&nbsp;<span style="color: var(--violet-ai);">def</span> execute_order(self):<br>
                        &nbsp;&nbsp;&nbsp;&nbsp;pair = <span style="color: var(--emerald-profit);">"BTC/USDT"</span><br>
                        &nbsp;&nbsp;&nbsp;&nbsp;risk = <span style="color: var(--amber-warn);">0.025</span><br>
                        &nbsp;&nbsp;&nbsp;&nbsp;sl_trail = <span style="color: var(--amber-warn);">True</span><br>
                        &nbsp;&nbsp;&nbsp;&nbsp;<span style="color: var(--violet-ai);">return</span> router.send(<br>
                        &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;pair, side=<span style="color: var(--emerald-profit);">"BUY"</span><br>
                        &nbsp;&nbsp;&nbsp;&nbsp;)
                    </div>
                    <button class="btn-luxury-primary" style="width: 100%; justify-content: center;"><i class="bi bi-cloud-arrow-up-fill"></i> اعمال بلوپرینت روی سرور</button>
                </div>
            </div>
        </div>

        <!-- Floating Copilot Prompt Bar -->
        <div class="floating-copilot-bar">
            <i class="bi bi-stars" style="color: var(--primary-accent); font-size: 1.3rem;"></i>
            <input type="text" class="copilot-input" placeholder="دستور یا تحلیل مورد نظر خود را بنویسید (مثلاً: آخرین سیگنال‌های سولانا را با اهرم ایمن نشان بده)...">
            <button class="btn-luxury-primary" style="padding: 0.5rem 1rem; border-radius: 9999px;"><i class="bi bi-arrow-left"></i></button>
        </div>
    </div>

{COMMON_SCRIPT_BLOCK}
</body>
</html>
"""

# ==============================================================================
# 4. TEMPLATE 4: MASTER LUXURY HYBRID (THE PINNACLE)
# ==============================================================================
def render_template_4():
    nav = get_nav_bar(4)
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>IBO-TS Master Luxury Hybrid | Next-Gen AI Trading Platform</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
{COMMON_STYLE_BLOCK}
        /* Top Live Ticker Tape Marquee */
        .ticker-bar {{
            background: var(--ticker-bg);
            border-bottom: 1px solid var(--border-subtle);
            padding: 0.5rem 1rem;
            overflow: hidden;
            white-space: nowrap;
            display: flex;
            align-items: center;
            gap: 2rem;
            font-size: 0.85rem;
        }}
        .ticker-item {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            font-weight: 700;
        }}
        .trade-preset-btn {{
            background: var(--bg-canvas-subtle);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            padding: 0.5rem 1rem;
            border-radius: 10px;
            font-weight: 700;
            font-size: 0.85rem;
            cursor: pointer;
            transition: all 0.2s ease;
        }}
        .trade-preset-btn:hover, .trade-preset-btn.active {{
            background: var(--primary-accent);
            color: #fff;
            border-color: var(--primary-accent);
        }}
        .floating-copilot-bar {{
            position: fixed;
            bottom: 1.5rem;
            left: 50%;
            transform: translateX(-50%);
            width: 90%;
            max-width: 820px;
            background: var(--bg-surface-glass);
            backdrop-filter: blur(24px);
            -webkit-backdrop-filter: blur(24px);
            border: 1px solid var(--border-subtle);
            border-radius: 9999px;
            padding: 0.5rem 1rem 0.5rem 1.5rem;
            display: flex;
            align-items: center;
            gap: 0.75rem;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.15);
            z-index: 99;
        }}
        .copilot-input {{
            flex: 1;
            background: transparent;
            border: none;
            outline: none;
            color: var(--text-primary);
            font-family: inherit;
            font-size: 0.95rem;
        }}
    </style>
</head>
<body>
    <canvas id="ibo-particle-canvas" class="ibo-particle-canvas"></canvas>

    <div class="app-content-layer">
        <!-- Live Crypto Ticker Bar -->
        <div class="ticker-bar">
            <div style="font-weight: 800; color: var(--primary-accent); display: flex; align-items: center; gap: 0.4rem;">
                <i class="bi bi-broadcast"></i> بازارهای زنده:
            </div>
            <div class="ticker-item"><span style="color: var(--text-muted);">BTC/USDT:</span> <span class="mono-val" style="color: var(--emerald-profit);">$73,420.50 (+3.84%)</span></div>
            <div class="ticker-item"><span style="color: var(--text-muted);">ETH/USDT:</span> <span class="mono-val" style="color: var(--emerald-profit);">$3,890.20 (+2.15%)</span></div>
            <div class="ticker-item"><span style="color: var(--text-muted);">SOL/USDT:</span> <span class="mono-val" style="color: var(--rose-loss);">$198.40 (-1.10%)</span></div>
            <div class="ticker-item"><span style="color: var(--text-muted);">BNB/USDT:</span> <span class="mono-val" style="color: var(--emerald-profit);">$645.10 (+1.45%)</span></div>
            <div class="ticker-item"><span style="color: var(--text-muted);">نوبیتکس تتر:</span> <span class="mono-val" style="color: var(--text-primary);">۶۹,۸۵۰ تومان</span></div>
            <div class="ticker-item"><span style="color: var(--text-muted);">والکس تتر:</span> <span class="mono-val" style="color: var(--text-primary);">۶۹,۸۴۰ تومان</span></div>
        </div>

        {nav}

        <div class="layout-container">
            <!-- Hero Announcement Banner -->
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1.5rem; margin-bottom: 2rem;">
                <div>
                    <div class="badge-pill" style="margin-bottom: 0.75rem;">
                        <span style="color: var(--primary-accent);"><i class="bi bi-gem"></i></span>
                        <span style="color: var(--text-primary);">ترکیب ابرلوکس Google Antigravity × DeepMind × Stitch</span>
                        <span style="color: var(--emerald-profit); font-size: 0.75rem; font-weight: 800;">● متصل به ۸۲۱ مارکت</span>
                    </div>
                    <h1 style="font-size: 2.8rem; font-weight: 900; line-height: 1.25;" class="spectrum-gradient-text">
                        هسته معاملاتی مستقل IBO-TS با موتور تحلیلی JEV 1.14
                    </h1>
                    <p style="font-size: 1.1rem; color: var(--text-secondary); max-width: 800px; margin-top: 0.5rem;">
                        سامانه متمرکز پایش، کشف سیگنال و سفارش‌گذاری سریع بر پایه هوش مصنوعی عمیق با پشتیبانی همزمان از دسکتاپ، تبلت، PWA و اپلیکیشن اندروید.
                    </p>
                </div>
                <div style="display: flex; gap: 0.75rem;">
                    <button class="btn-luxury-primary" style="padding: 0.85rem 1.75rem; font-size: 1rem;"><i class="bi bi-lightning-charge-fill"></i> فعال‌سازی تردینگ خودکار</button>
                </div>
            </div>

            <!-- Prime Signal Highlight Banner -->
            <div class="glass-card" style="padding: 1.75rem; border-right: 5px solid var(--emerald-profit); margin-bottom: 2rem;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 1rem; margin-bottom: 1rem;">
                    <div style="display: flex; align-items: center; gap: 0.75rem;">
                        <span style="background: rgba(5, 150, 105, 0.15); color: var(--emerald-profit); font-weight: 800; padding: 0.35rem 0.95rem; border-radius: 9999px; font-size: 0.85rem;">
                            <i class="bi bi-arrow-up-right-circle-fill me-1"></i> LONG سیگنال برتر بازار
                        </span>
                        <span style="background: rgba(37, 99, 235, 0.12); color: var(--primary-accent); font-weight: 700; padding: 0.35rem 0.95rem; border-radius: 9999px; font-size: 0.85rem;">
                            <i class="bi bi-cpu-fill me-1"></i> تاییدیه هم‌پوشانی JEV 1.14
                        </span>
                    </div>
                    <span class="mono-val" style="font-size: 0.85rem; color: var(--text-muted);"><i class="bi bi-clock-history me-1"></i> سیگنال تایید شده (۱ دقیقه پیش)</span>
                </div>

                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.25rem; align-items: center;">
                    <div>
                        <div style="font-weight: 800; font-size: 1.6rem; margin-bottom: 0.25rem;">BTC / USDT <span class="mono-val" style="font-size: 0.9rem; color: var(--primary-accent);">اهرم ایمن 15x</span></div>
                        <div class="mono-val" style="color: var(--text-secondary); font-size: 0.95rem;">ورود: $ 73,420.50 | هدف: $ 76,850 (+18.4%)</div>
                    </div>
                    <div>
                        <div style="font-size: 0.8rem; color: var(--text-muted);">نسبت ریسک به ریوارد:</div>
                        <div class="mono-val" style="font-size: 1.2rem; font-weight: 800; color: var(--emerald-profit);">1 : 3.65 (تایید شده)</div>
                    </div>
                    <div style="display: flex; justify-content: flex-end;">
                        <button class="btn-luxury-primary" style="padding: 0.75rem 1.5rem;"><i class="bi bi-lightning-charge-fill"></i> ثبت فوری روی بایننس و بای‌بیت</button>
                    </div>
                </div>
            </div>

            <!-- Quantitative Risk Shield & Quick Presets -->
            <div class="grid-2" style="margin-bottom: 2rem;">
                <!-- Preset Controls -->
                <div class="glass-card" style="padding: 1.75rem;">
                    <h3 style="font-size: 1.15rem; font-weight: 800; margin-bottom: 1rem;"><i class="bi bi-sliders text-primary me-2"></i> کنترل سریع حجم سفارش و مدیریت مارجین</h3>
                    <div style="display: flex; gap: 0.75rem; margin-bottom: 1.25rem; flex-wrap: wrap;">
                        <button class="trade-preset-btn">۲۵٪ موجودی</button>
                        <button class="trade-preset-btn active">۵۰٪ موجودی</button>
                        <button class="trade-preset-btn">۷۵٪ موجودی</button>
                        <button class="trade-preset-btn">۱۰۰٪ موجودی</button>
                    </div>
                    <div style="display: flex; justify-content: space-between; align-items: center; font-size: 0.9rem; color: var(--text-secondary);">
                        <span>مارجین تخمینی از والت فعال:</span>
                        <span class="mono-val" style="color: var(--emerald-profit); font-weight: 800;">2,500.00 USDT</span>
                    </div>
                </div>

                <!-- Risk Shield -->
                <div class="glass-card" style="padding: 1.75rem;">
                    <h3 style="font-size: 1.15rem; font-weight: 800; margin-bottom: 1rem;"><i class="bi bi-shield-lock-fill text-warning me-2"></i> سپر هوشمند ریسک و مدارشکن دراوداون</h3>
                    <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 1rem;">
                        <div style="background: var(--bg-canvas-subtle); padding: 1rem; border-radius: 12px; border: 1px solid var(--border-subtle);">
                            <div style="font-size: 0.78rem; color: var(--text-muted);">سقف ریسک هر پوزیشن</div>
                            <div class="mono-val" style="font-size: 1.25rem; font-weight: 800; color: var(--emerald-profit);">3.5% (محدود به ۵٪)</div>
                        </div>
                        <div style="background: var(--bg-canvas-subtle); padding: 1rem; border-radius: 12px; border: 1px solid var(--border-subtle);">
                            <div style="font-size: 0.78rem; color: var(--text-muted);">افت ۲۴ ساعته مدارشکن</div>
                            <div class="mono-val" style="font-size: 1.25rem; font-weight: 800; color: var(--primary-accent);">1.8% (آستانه ۵٪)</div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Multi-Exchange Connectivity Grid -->
            <div class="glass-card" style="padding: 2rem;">
                <h3 style="font-size: 1.25rem; font-weight: 800; margin-bottom: 1.25rem;"><i class="bi bi-hdd-network text-primary me-2"></i> وضعیت اتصال صرافی‌های متصل</h3>
                <div class="grid-4">
                    <div style="background: var(--bg-canvas-subtle); padding: 1.25rem; border-radius: 14px; border: 1px solid var(--border-subtle);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                            <span style="font-weight: 800;">Binance Futures</span>
                            <span style="color: var(--emerald-profit); font-size: 0.75rem;"><i class="bi bi-circle-fill"></i> متصل</span>
                        </div>
                        <div class="mono-val" style="font-size: 0.85rem; color: var(--text-muted);">پینگ: 14 ms | API v3</div>
                    </div>

                    <div style="background: var(--bg-canvas-subtle); padding: 1.25rem; border-radius: 14px; border: 1px solid var(--border-subtle);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                            <span style="font-weight: 800;">Bybit Unified</span>
                            <span style="color: var(--emerald-profit); font-size: 0.75rem;"><i class="bi bi-circle-fill"></i> متصل</span>
                        </div>
                        <div class="mono-val" style="font-size: 0.85rem; color: var(--text-muted);">پینگ: 18 ms | v5</div>
                    </div>

                    <div style="background: var(--bg-canvas-subtle); padding: 1.25rem; border-radius: 14px; border: 1px solid var(--border-subtle);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                            <span style="font-weight: 800;">نوبیتکس (Nobitex)</span>
                            <span style="color: var(--emerald-profit); font-size: 0.75rem;"><i class="bi bi-circle-fill"></i> متصل</span>
                        </div>
                        <div class="mono-val" style="font-size: 0.85rem; color: var(--text-muted);">پینگ: 22 ms | Spot</div>
                    </div>

                    <div style="background: var(--bg-canvas-subtle); padding: 1.25rem; border-radius: 14px; border: 1px solid var(--border-subtle);">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                            <span style="font-weight: 800;">والکس (Wallex)</span>
                            <span style="color: var(--emerald-profit); font-size: 0.75rem;"><i class="bi bi-circle-fill"></i> متصل</span>
                        </div>
                        <div class="mono-val" style="font-size: 0.85rem; color: var(--text-muted);">پینگ: 24 ms | OTC/Spot</div>
                    </div>
                </div>
            </div>
        </div>

        <!-- Floating Stitch-Style AI Copilot Bar -->
        <div class="floating-copilot-bar">
            <i class="bi bi-stars" style="color: var(--primary-accent); font-size: 1.35rem;"></i>
            <input type="text" class="copilot-input" placeholder="دستور یا تحلیل مورد نظر خود را بنویسید (مثلاً: آخرین سیگنال‌های اتریوم و سولانا را با اهرم ایمن نشان بده)...">
            <button class="btn-luxury-primary" style="padding: 0.5rem 1rem; border-radius: 9999px;"><i class="bi bi-arrow-left"></i></button>
        </div>
    </div>

{COMMON_SCRIPT_BLOCK}
</body>
</html>
"""

# ==============================================================================
# 5. TEMPLATE GALLERY INDEX (COMPARISON SHOWCASE)
# ==============================================================================
def render_index():
    nav = get_nav_bar(0)
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <title>IBO-TS Luxury Templates Gallery | مقایسه تمپلیت‌های لوکس هوش مصنوعی</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
    <style>
{COMMON_STYLE_BLOCK}
        .gallery-header {{
            text-align: center;
            padding: 3rem 1rem 2rem;
            max-width: 960px;
            margin: 0 auto;
        }}
        .template-preview-card {{
            padding: 2rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            position: relative;
            overflow: hidden;
        }}
        .source-link-pill {{
            background: var(--bg-canvas-subtle);
            border: 1px solid var(--border-subtle);
            color: var(--primary-accent);
            padding: 0.25rem 0.75rem;
            border-radius: 8px;
            font-size: 0.75rem;
            text-decoration: none;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            transition: all 0.2s ease;
        }}
        .source-link-pill:hover {{
            background: var(--primary-accent);
            color: #fff;
        }}
    </style>
</head>
<body>
    <canvas id="ibo-particle-canvas" class="ibo-particle-canvas"></canvas>

    <div class="app-content-layer">
        {nav}

        <div class="layout-container">
            <!-- Gallery Header -->
            <section class="gallery-header">
                <div class="badge-pill" style="margin-bottom: 0.75rem;">
                    <i class="bi bi-stars text-primary"></i>
                    <span>کلکسیون تمپلیت‌های فوق لوکس IBO-TS بر پایه تکنولوژی REA</span>
                </div>
                <h1 style="font-size: 3rem; font-weight: 900; line-height: 1.25;" class="spectrum-gradient-text">
                    مقایسه و انتخاب رابط کاربری هوشمند نسل آینده
                </h1>
                <p style="font-size: 1.15rem; color: var(--text-secondary); max-width: 760px; margin: 1rem auto 0;">
                    تمام تمپلیت‌ها مجهز به کانواس فیزیک ذرات واکنش‌گرا به موس و تاچ، تایپوگرافی چرخان خودکار، تم پیش‌فرض لایت و دارک، و طیف‌های گرادیانتی متحرک هستند.
                </p>
            </section>

            <!-- 4 Template Cards Grid -->
            <section class="grid-2" style="margin-top: 2rem;">
                <!-- Template 1 -->
                <div class="glass-card template-preview-card">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <span class="badge-pill" style="color: var(--primary-accent);"><i class="bi bi-cpu-fill"></i> تمپلیت شماره ۱</span>
                            <a href="https://antigravity.google/" target="_blank" class="source-link-pill"><i class="bi bi-box-arrow-up-right"></i> منبع: antigravity.google</a>
                        </div>
                        <h3 style="font-size: 1.45rem; font-weight: 900; margin-bottom: 0.75rem;">تمپلیت ۱: استایل Google Antigravity</h3>
                        <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.5rem;">
                            طراحی شده با الهام مستقیم از معماری وبسایت رسمی گوگل آنتی‌گرویتی. دارای ساختار پیل‌های بیضوی معلق، جدول سیگنال‌های با کانفلوئنس بالا، و هارمونی نوری دقیق.
                        </p>
                    </div>
                    <div style="display: flex; gap: 0.75rem;">
                        <a href="template_1_antigravity.html" class="btn-luxury-primary" style="flex: 1; justify-content: center;"><i class="bi bi-eye-fill"></i> باز کردن تمپلیت ۱</a>
                    </div>
                </div>

                <!-- Template 2 -->
                <div class="glass-card template-preview-card">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <span class="badge-pill" style="color: var(--violet-ai);"><i class="bi bi-diagram-3-fill"></i> تمپلیت شماره ۲</span>
                            <a href="https://deepmind.google/" target="_blank" class="source-link-pill"><i class="bi bi-box-arrow-up-right"></i> منبع: deepmind.google</a>
                        </div>
                        <h3 style="font-size: 1.45rem; font-weight: 900; margin-bottom: 0.75rem;">تمپلیت ۲: استایل Google DeepMind</h3>
                        <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.5rem;">
                            رویکرد پژوهشی و آکادمیک با محوریت مدل‌های عصبی ترنسفورمر، معیارهای ریاضیات مالی، ضریب شارپ، ماتریس اطلاعات انتروپی بازار و تله‌متری لایو تصمیم‌گیری.
                        </p>
                    </div>
                    <div style="display: flex; gap: 0.75rem;">
                        <a href="template_2_deepmind.html" class="btn-luxury-primary" style="flex: 1; justify-content: center;"><i class="bi bi-eye-fill"></i> باز کردن تمپلیت ۲</a>
                    </div>
                </div>

                <!-- Template 3 -->
                <div class="glass-card template-preview-card">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <span class="badge-pill" style="color: var(--amber-warn);"><i class="bi bi-brush-fill"></i> تمپلیت شماره ۳</span>
                            <a href="https://stitch.google.com/" target="_blank" class="source-link-pill"><i class="bi bi-box-arrow-up-right"></i> منبع: stitch.google.com</a>
                        </div>
                        <h3 style="font-size: 1.45rem; font-weight: 900; margin-bottom: 0.75rem;">تمپلیت ۳: استایل Google Stitch Studio</h3>
                        <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.5rem;">
                            محیط تعاملی ۳ پانله شامل پرامپت‌های سریع هوش مصنوعی، بوم بصری نمودار، بلوپرینت استراتژی و نوار ورودی شناور برای کنترل پلتفرم با زبان طبیعی.
                        </p>
                    </div>
                    <div style="display: flex; gap: 0.75rem;">
                        <a href="template_3_stitch.html" class="btn-luxury-primary" style="flex: 1; justify-content: center;"><i class="bi bi-eye-fill"></i> باز کردن تمپلیت ۳</a>
                    </div>
                </div>

                <!-- Template 4: Master Luxury -->
                <div class="glass-card template-preview-card" style="border: 2px solid var(--primary-accent);">
                    <div>
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                            <span class="badge-pill" style="background: linear-gradient(135deg, var(--primary-accent), var(--violet-ai)); color: #fff;"><i class="bi bi-gem"></i> تمپلیت شماره ۴ (مستر هیبرید)</span>
                            <span style="font-size: 0.8rem; font-weight: 800; color: var(--emerald-profit);">● نسخه نهایی توصیه شده</span>
                        </div>
                        <h3 style="font-size: 1.45rem; font-weight: 900; margin-bottom: 0.75rem;" class="spectrum-gradient-text">تمپلیت ۴: مستر لوکس هیبرید (Master Luxury Hybrid)</h3>
                        <p style="color: var(--text-secondary); font-size: 0.95rem; line-height: 1.7; margin-bottom: 1.5rem;">
                            شاهکار ترکیبی از بهترین المان‌های هر سه پلتفرم: تیکر مارکی زنده، سپر ریسک مدارشکن، کنترل سریع پریست‌های معاملاتی، وضعیت صرافی‌ها و تایپوگرافی ذرات متحرک خودکار.
                        </p>
                    </div>
                    <div style="display: flex; gap: 0.75rem;">
                        <a href="template_4_master_luxury.html" class="btn-luxury-primary" style="flex: 1; justify-content: center; background: linear-gradient(135deg, #2563EB, #7C3AED);"><i class="bi bi-lightning-charge-fill"></i> مشاهده مستر تمپلیت ۴</a>
                    </div>
                </div>
            </section>
        </div>
    </div>

{COMMON_SCRIPT_BLOCK}
</body>
</html>
"""

# ==============================================================================
# MAIN BUILD & SYNC
# ==============================================================================
def main():
    templates = {
        "template_1_antigravity.html": render_template_1(),
        "template_2_deepmind.html": render_template_2(),
        "template_3_stitch.html": render_template_3(),
        "template_4_master_luxury.html": render_template_4(),
        "index.html": render_index()
    }

    for name, content in templates.items():
        for out_dir in OUTPUT_DIRS:
            dest = os.path.join(out_dir, name)
            with open(dest, "w", encoding="utf-8") as f:
                f.write(content)
            print(f"Generated: {dest} ({len(content)} bytes)")

    print("\nAll templates successfully built in UTF-8 across backend/static/templates and pages/templates.")

if __name__ == "__main__":
    main()
