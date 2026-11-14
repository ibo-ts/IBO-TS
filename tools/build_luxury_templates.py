# -*- coding: utf-8 -*-
"""
IBO-TS Luxury Templates Builder
Generates 4 Luxury Templates + Showcase Gallery with:
1. Interactive Particle Mesh ("صفحه مشبک دانه‌دانه")
2. Autonomous Idle Typography Morphing ("IBO-TS", "AUTONOMOUS AI", "JEV 1.14 QUANT", "821 MARKETS")
3. Instant Point-of-Contact Scatter & Dispersion on Mouse/Touch
4. Default Luxury Light Mode (data-theme="light") with instant Dark Mode Toggle
5. Animated Gradient Spectrum Flow on Key Typography & Badges
6. Google Antigravity, DeepMind, and Stitch UI/UX Integration
"""

import os
import shutil

OUTPUT_DIRS = [
    os.path.abspath("backend/static/templates"),
    os.path.abspath("pages/templates")
]

COMMON_HEAD = """
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover, interactive-widget=resizes-content">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500;600;700;800&family=Vazirmatn:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css">
"""

COMMON_STYLES = """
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

        /* Fixed Interactive Particle Mesh Canvas */
        .ibo-particle-canvas {
            position: fixed;
            top: 0;
            left: 0;
            width: 100vw;
            height: 100vh;
            pointer-events: none;
            z-index: 1;
        }

        /* UI Layer with crisp backdrop blur */
        .app-content-layer {
            position: relative;
            z-index: 2;
        }

        /* Moving Gradient Spectrum Flow Typography */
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

        /* Glassmorphism Card Style */
        .glass-card {
            background: var(--bg-surface-glass);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border: 1px solid var(--border-subtle);
            border-radius: 18px;
            box-shadow: var(--card-shadow);
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s ease;
        }

        .glass-card:hover {
            transform: translateY(-3px);
            box-shadow: var(--card-hover-shadow);
            border-color: var(--border-focus);
        }

        /* Top Navigation Bar */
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
            font-size: 1.2rem;
            font-weight: 900;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
        }

        .nav-links {
            display: flex;
            align-items: center;
            gap: 1.25rem;
        }

        .nav-link-item {
            color: var(--text-secondary);
            text-decoration: none;
            font-weight: 600;
            font-size: 0.92rem;
            padding: 0.4rem 0.85rem;
            border-radius: 8px;
            transition: all 0.2s ease;
        }

        .nav-link-item:hover, .nav-link-item.active {
            color: var(--text-primary);
            background: var(--bg-canvas-subtle);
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
            font-size: 0.8rem;
            font-weight: 700;
            border: 1px solid var(--border-subtle);
            background: var(--bg-canvas-subtle);
        }
"""

COMMON_SCRIPT = """
    <script src="../js/ibo_particle_engine.js"></script>
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            // Initialize Interactive Particle Canvas with Autonomous Typography Morphing
            const engine = new IboParticleEngine('ibo-particle-canvas', {
                defaultTheme: document.documentElement.getAttribute('data-theme') || 'light',
                texts: ['IBO-TS', 'AUTONOMOUS AI', 'JEV 1.14 QUANT', '821 MARKETS']
            });

            // Theme Toggle Button
            const themeBtn = document.getElementById('theme-toggle-btn');
            if (themeBtn) {
                // Set initial icon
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
        });
    </script>
"""

print("Writing template definitions...")

