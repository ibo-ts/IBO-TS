with open('backend/static/css/template.css', 'r', encoding='utf-8') as f:
    text = f.read()

start_idx = text.find('#tpl-page-loader {')
end_marker = '/* ─── In-App Floating Glass Offline Banner ─── */'
end_idx = text.find(end_marker)

new_loader_and_dark_css = '''#tpl-page-loader {
  position: fixed;
  inset: 0;
  z-index: 9999999;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: radial-gradient(circle at 50% 35%, #FFFFFF 0%, #F8FAFC 65%, #EFF6FF 100%);
  transition: opacity 0.5s cubic-bezier(0.4, 0, 0.2, 1), visibility 0.5s ease;
  user-select: none;
  padding: 1.5rem;
  overflow: hidden;
}

[data-theme="dark"] #tpl-page-loader {
  background: radial-gradient(circle at 50% 35%, #111827 0%, #0B0E14 65%, #05070A 100%) !important;
}

#tpl-page-loader.tpl-loader-hidden {
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
}

.tpl-loader-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  max-width: 540px;
  width: 100%;
  position: relative;
  z-index: 2;
}

.tpl-loader-brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  margin-bottom: 1.5rem;
}

.tpl-loader-logo-wrap {
  position: relative;
  width: 86px;
  height: 86px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.4rem;
}

.tpl-loader-logo-halo {
  position: absolute;
  inset: -12px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(99, 102, 241, 0.35) 0%, rgba(16, 185, 129, 0.15) 50%, transparent 72%);
  animation: tpl-halo-pulse 3s ease-in-out infinite;
  filter: blur(8px);
}

.tpl-loader-logo {
  position: relative;
  width: 78px;
  height: 78px;
  object-fit: contain;
  filter: drop-shadow(0 8px 24px rgba(79, 70, 229, 0.28));
  animation: tpl-logo-breathe 2.4s ease-in-out infinite;
}

.tpl-loader-title {
  font-family: 'Vazirmatn', -apple-system, sans-serif;
  font-size: 1.55rem;
  font-weight: 900;
  letter-spacing: 0.5px;
  background: linear-gradient(135deg, #4F46E5 0%, #2563EB 50%, #10B981 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  text-fill-color: transparent;
}

[data-theme="dark"] .tpl-loader-title {
  background: linear-gradient(135deg, #818CF8 0%, #38BDF8 50%, #34D399 100%) !important;
  -webkit-background-clip: text !important;
  -webkit-text-fill-color: transparent !important;
}

.tpl-loader-sub {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  font-weight: 800;
  letter-spacing: 2px;
  color: #64748B;
  text-transform: uppercase;
}

[data-theme="dark"] .tpl-loader-sub {
  color: #94A3B8 !important;
}

/* Slogan Container & Animation */
.tpl-loader-slogan-wrap {
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 1.1rem 0 1.5rem;
  padding: 0.4rem 1rem;
}

.tpl-loader-slogan {
  font-family: 'Vazirmatn', -apple-system, sans-serif;
  font-size: clamp(0.92rem, 2.5vw, 1.12rem);
  font-weight: 800;
  line-height: 1.7;
  text-align: center;
  background: linear-gradient(135deg, #1E293B 0%, #4F46E5 50%, #059669 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  text-fill-color: transparent;
  animation: tpl-slogan-glow 2.8s ease-in-out infinite;
}

[data-theme="dark"] .tpl-loader-slogan {
  background: linear-gradient(135deg, #F8FAFC 0%, #A5B4FC 50%, #6EE7B7 100%) !important;
  -webkit-background-clip: text !important;
  -webkit-text-fill-color: transparent !important;
}

/* Multi-Spectrum Progress Track */
.tpl-loader-track {
  position: relative;
  width: min(320px, 80vw);
  height: 5px;
  background: rgba(15, 23, 42, 0.08);
  border-radius: 999px;
  overflow: hidden;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.06);
}

[data-theme="dark"] .tpl-loader-track {
  background: rgba(255, 255, 255, 0.12) !important;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.5);
}

.tpl-loader-beam {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 140px;
  border-radius: 999px;
  background: linear-gradient(
    90deg,
    rgba(239, 68, 68, 0) 0%,
    #EF4444 15%,
    #F59E0B 35%,
    #10B981 55%,
    #06B6D4 75%,
    #4F46E5 90%,
    #8B5CF6 100%
  );
  box-shadow: 0 0 16px 2px rgba(79, 70, 229, 0.65);
  animation: tpl-beam-runner 1.8s cubic-bezier(0.4, 0, 0.2, 1) infinite;
}

/* Animated Interactive Domain Badge */
.tpl-loader-domain-pill {
  margin-top: 1.6rem;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.45rem 1.1rem;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.85);
  border: 1.5px solid rgba(79, 70, 229, 0.22);
  box-shadow: 0 6px 18px -4px rgba(79, 70, 229, 0.16);
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.85rem;
  font-weight: 800;
  color: #4F46E5;
  letter-spacing: 0.5px;
  animation: tpl-pill-float 3s ease-in-out infinite;
}

[data-theme="dark"] .tpl-loader-domain-pill {
  background: rgba(21, 29, 48, 0.85) !important;
  border-color: rgba(99, 102, 241, 0.35) !important;
  color: #A5B4FC !important;
  box-shadow: 0 8px 24px -4px rgba(0, 0, 0, 0.5), 0 0 14px rgba(99, 102, 241, 0.2) !important;
}

.tpl-loader-domain-pill .live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #10B981;
  box-shadow: 0 0 10px #10B981;
  animation: tpl-dot-pulse 1.4s ease-in-out infinite;
}

/* Keyframes */
@keyframes tpl-beam-runner {
  0% {
    left: -150px;
    opacity: 0;
  }
  20% {
    opacity: 1;
  }
  80% {
    opacity: 1;
  }
  100% {
    left: 100%;
    opacity: 0;
  }
}

@keyframes tpl-logo-breathe {
  0%, 100% {
    transform: scale(1) translateY(0);
    filter: drop-shadow(0 8px 20px rgba(79, 70, 229, 0.25));
  }
  50% {
    transform: scale(1.06) translateY(-3px);
    filter: drop-shadow(0 14px 28px rgba(79, 70, 229, 0.42));
  }
}

@keyframes tpl-halo-pulse {
  0%, 100% {
    transform: scale(0.9);
    opacity: 0.4;
  }
  50% {
    transform: scale(1.18);
    opacity: 0.85;
  }
}

@keyframes tpl-slogan-glow {
  0%, 100% {
    filter: drop-shadow(0 2px 8px rgba(79, 70, 229, 0.12));
    transform: translateY(0);
  }
  50% {
    filter: drop-shadow(0 4px 14px rgba(16, 185, 129, 0.28));
    transform: translateY(-2px);
  }
}

@keyframes tpl-pill-float {
  0%, 100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-3px);
  }
}

@keyframes tpl-dot-pulse {
  0%, 100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.4);
    opacity: 0.6;
  }
}

/* ==========================================================================
   GLOBAL DARK MODE HARDENING & RICH GRADIENT CARDS
   Eliminates all accidental white/light cards across 100% of pages
   ========================================================================== */
[data-theme="dark"] {
  --canvas-bg: #0B0E14;
  --canvas-subtle: #111726;
  --canvas-card: #151D30;
  --canvas-contrast: #1C263D;
  --border-light: #202A3E;
  --border-medium: #2D3A54;
  --text-heading: #F8FAFC;
  --text-body: #CBD5E1;
  --text-muted: #94A3B8;
  --card-bg: #151D30;
}

[data-theme="dark"] .kpi-card,
[data-theme="dark"] .card,
[data-theme="dark"] .feature-card,
[data-theme="dark"] .dl-card,
[data-theme="dark"] .download-card,
[data-theme="dark"] .about-badge-item,
[data-theme="dark"] .chart-card,
[data-theme="dark"] .perf-card,
[data-theme="dark"] .signals-desk-card,
[data-theme="dark"] .plan-card,
[data-theme="dark"] .pricing-card,
[data-theme="dark"] .faq-item,
[data-theme="dark"] .accordion-item,
[data-theme="dark"] .review-card,
[data-theme="dark"] .step-card,
[data-theme="dark"] .support-card,
[data-theme="dark"] .settings-card,
[data-theme="dark"] .auth-card,
[data-theme="dark"] .modal-container-box,
[data-theme="dark"] .modal-content,
[data-theme="dark"] .exchange-card,
[data-theme="dark"] .terminal-card,
[data-theme="dark"] .executive-terminal {
  background: linear-gradient(145deg, #161F33 0%, #111728 100%) !important;
  border-color: #202A3E !important;
  color: #CBD5E1 !important;
  box-shadow: 0 10px 28px -6px rgba(0, 0, 0, 0.55), inset 0 1px 0 rgba(255, 255, 255, 0.05) !important;
}

[data-theme="dark"] .download-card:hover,
[data-theme="dark"] .kpi-card:hover,
[data-theme="dark"] .feature-card:hover,
[data-theme="dark"] .plan-card:hover,
[data-theme="dark"] .about-badge-item:hover {
  background: linear-gradient(145deg, #1C2640 0%, #151D30 100%) !important;
  border-color: #4F46E5 !important;
  box-shadow: 0 14px 32px -4px rgba(0, 0, 0, 0.7), 0 0 18px rgba(79, 70, 229, 0.25) !important;
}

[data-theme="dark"] .badge-spectrum-1 {
  background: linear-gradient(135deg, rgba(79, 70, 229, 0.18), #151D30) !important;
  border-color: rgba(99, 102, 241, 0.45) !important;
}

[data-theme="dark"] .badge-spectrum-2 {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.18), #151D30) !important;
  border-color: rgba(16, 185, 129, 0.45) !important;
}

[data-theme="dark"] .badge-spectrum-3 {
  background: linear-gradient(135deg, rgba(245, 158, 11, 0.18), #151D30) !important;
  border-color: rgba(245, 158, 11, 0.45) !important;
}

[data-theme="dark"] .badge-spectrum-4 {
  background: linear-gradient(135deg, rgba(236, 72, 153, 0.18), #151D30) !important;
  border-color: rgba(236, 72, 153, 0.45) !important;
}

[data-theme="dark"] details {
  background: linear-gradient(145deg, #161F33 0%, #111728 100%) !important;
  border-color: #202A3E !important;
  color: #CBD5E1 !important;
}

[data-theme="dark"] summary {
  color: #F8FAFC !important;
}

[data-theme="dark"] .kpi-card h3,
[data-theme="dark"] .card h3,
[data-theme="dark"] .feature-card h3,
[data-theme="dark"] .about-badge-item h4,
[data-theme="dark"] .download-card h3,
[data-theme="dark"] .download-card h4 {
  color: #F8FAFC !important;
}

[data-theme="dark"] .kpi-card p,
[data-theme="dark"] .card p,
[data-theme="dark"] .feature-card p,
[data-theme="dark"] .about-badge-item p,
[data-theme="dark"] .download-card p {
  color: #94A3B8 !important;
}

[data-theme="dark"] .marquee-bar,
[data-theme="dark"] .hero-section {
  background: #0B0E14 !important;
}

'''

text = text[:start_idx] + new_loader_and_dark_css + text[end_idx:]
with open('backend/static/css/template.css', 'w', encoding='utf-8') as f:
    f.write(text)

print('template.css updated successfully with animated loader and global dark mode hardening')

