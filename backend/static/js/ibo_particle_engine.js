/**
 * ==============================================================================
 * IBO-TS Interactive Particle Mesh & Morphing Engine (Antigravity × DeepMind DNA)
 * ==============================================================================
 * Features:
 *  1. Interactive Fluid Particle Mesh ("صفحه مشبک دانه‌دانه"):
 *     - Background grid/canvas with thousands of physics particles.
 *     - Real-time elastic repulsion: moving mouse or dragging finger scatters dots away.
 *     - Contact-Point Dispersion: tapping or moving cursor explodes/scatters particles
 *       outward from that exact point of contact.
 *  2. Autonomous Typography & Slogan Morphing:
 *     - When the page is idle (no mouse/touch and no scrolling for > 2.0s),
 *       particles smoothly fly and assemble into crisp typography:
 *       1) "IBO-TS"
 *       2) "AUTONOMOUS AI"
 *       3) "JEV 1.14 QUANT"
 *       4) "821 MARKETS"
 *     - As soon as the user touches or moves the mouse, particles immediately scatter
 *       and return to their organic reactive state.
 *  3. Dual-Theme Palette Support (Light Theme Default):
 *     - Light Theme (DEFAULT):
 *       80% High-Contrast Obsidian / Charcoal Slate (#0F172A, #1E293B, #334155, #020617)
 *       20% Vibrant Rich Accents (#2563EB Blue, #059669 Emerald, #7C3AED Violet, #E11D48 Rose, #D97706 Amber).
 *     - Dark Theme:
 *       80% Luminous Crisp White / Silver (#FFFFFF, #F8FAFC, #E2E8F0, #CBD5E1)
 *       20% Radiant Accents (#38BDF8 Cyan, #10B981 Emerald, #A855F7 Purple, #FB7185 Rose, #F59E0B Gold).
 *     - Automatic reactive palette swap via MutationObserver on [data-theme].
 *  4. High-Performance 60-120fps Rendering:
 *     - Offscreen text sampling with sub-pixel canvas rendering.
 *     - Velocity damping, spring restitution, and viewport boundary checks.
 * ==============================================================================
 */

(function (root, factory) {
    if (typeof define === 'function' && define.amd) {
        define([], factory);
    } else if (typeof module === 'object' && module.exports) {
        module.exports = factory();
    } else {
        root.IboParticleEngine = factory();
    }
}(typeof self !== 'undefined' ? self : this, function () {
    'use strict';

    class ParticleEngine {
        constructor(canvasId, options = {}) {
            this.canvas = typeof canvasId === 'string' ? document.getElementById(canvasId) : canvasId;
            if (!this.canvas) {
                console.warn('[IboParticleEngine] Canvas element not found:', canvasId);
                return;
            }
            this.ctx = this.canvas.getContext('2d');
            this.options = Object.assign({
                density: window.innerWidth < 768 ? 9 : 7, // distance between particles
                mouseRadius: window.innerWidth < 768 ? 95 : 150,
                repulsionForce: 9.0,
                springStrength: 0.058,
                damping: 0.86,
                morphIdleDelay: 2000, // ms of idle before morphing
                morphCycleDelay: 6500, // ms to display each text
                defaultTheme: 'light', // light theme is default
                texts: ['IBO-TS', 'AUTONOMOUS AI', 'JEV 1.14 QUANT', '821 MARKETS']
            }, options);

            this.particles = [];
            this.mouse = { x: -9999, y: -9999, radius: this.options.mouseRadius, active: false };
            this.isIdle = false;
            this.lastInteractionTime = performance.now();
            this.currentTextIndex = 0;
            this.morphState = 'idle-grid'; // 'idle-grid' or 'text'
            this.lastMorphTime = 0;
            this.theme = this.getInitialTheme();
            this.animationFrameId = null;

            this.init();
        }

        getInitialTheme() {
            const domTheme = document.documentElement.getAttribute('data-theme') || 
                             document.body.getAttribute('data-theme');
            if (domTheme) return domTheme;
            const saved = localStorage.getItem('ibo_theme');
            if (saved) return saved;
            return this.options.defaultTheme;
        }

        init() {
            this.resize();
            this.bindEvents();
            this.createGridParticles();
            this.animate();
        }

        bindEvents() {
            window.addEventListener('resize', () => {
                this.resize();
                this.createGridParticles();
                if (this.morphState === 'text') {
                    this.sampleText(this.options.texts[this.currentTextIndex]);
                }
            }, { passive: true });

            // Disperse particles violently away from a specific contact point
            const triggerDispersalAt = (x, y, strength = 18) => {
                this.mouse.x = x;
                this.mouse.y = y;
                this.mouse.active = true;
                this.lastInteractionTime = performance.now();

                // If in text mode, explode back into fluid grid
                if (this.morphState === 'text' || this.isIdle) {
                    this.isIdle = false;
                    this.morphState = 'idle-grid';
                    this.resetToGrid();
                }

                // Apply radial explosive impulse from (x, y)
                for (let i = 0; i < this.particles.length; i++) {
                    const p = this.particles[i];
                    const dx = p.x - x;
                    const dy = p.y - y;
                    const dist = Math.hypot(dx, dy) || 1;
                    if (dist < 320) {
                        const impulse = (1 - dist / 320) * strength;
                        const angle = Math.atan2(dy, dx);
                        p.vx += Math.cos(angle) * impulse + (Math.random() - 0.5) * 3;
                        p.vy += Math.sin(angle) * impulse + (Math.random() - 0.5) * 3;
                    }
                }
            };

            const onPointerMove = (e) => {
                const rect = this.canvas.getBoundingClientRect();
                const x = e.clientX - rect.left;
                const y = e.clientY - rect.top;
                
                if (this.morphState === 'text') {
                    triggerDispersalAt(x, y, 22);
                } else {
                    this.mouse.x = x;
                    this.mouse.y = y;
                    this.mouse.active = true;
                    this.lastInteractionTime = performance.now();
                    this.isIdle = false;
                }
            };

            const onPointerDown = (e) => {
                const rect = this.canvas.getBoundingClientRect();
                const x = e.clientX - rect.left;
                const y = e.clientY - rect.top;
                triggerDispersalAt(x, y, 30);
            };

            const onPointerLeave = () => {
                this.mouse.x = -9999;
                this.mouse.y = -9999;
                this.mouse.active = false;
            };

            // Mouse and Pointer listeners
            window.addEventListener('mousemove', onPointerMove, { passive: true });
            window.addEventListener('pointermove', onPointerMove, { passive: true });
            window.addEventListener('mousedown', onPointerDown, { passive: true });
            window.addEventListener('pointerdown', onPointerDown, { passive: true });
            window.addEventListener('mouseleave', onPointerLeave, { passive: true });

            // Touch events for mobile/tablet/PWA
            window.addEventListener('touchstart', (e) => {
                if (e.touches.length > 0) {
                    const rect = this.canvas.getBoundingClientRect();
                    const x = e.touches[0].clientX - rect.left;
                    const y = e.touches[0].clientY - rect.top;
                    triggerDispersalAt(x, y, 32);
                }
            }, { passive: true });

            window.addEventListener('touchmove', (e) => {
                if (e.touches.length > 0) {
                    const rect = this.canvas.getBoundingClientRect();
                    const x = e.touches[0].clientX - rect.left;
                    const y = e.touches[0].clientY - rect.top;
                    if (this.morphState === 'text') {
                        triggerDispersalAt(x, y, 24);
                    } else {
                        this.mouse.x = x;
                        this.mouse.y = y;
                        this.mouse.active = true;
                        this.lastInteractionTime = performance.now();
                        this.isIdle = false;
                    }
                }
            }, { passive: true });

            window.addEventListener('touchend', onPointerLeave, { passive: true });

            // Scroll listener: keep particles reactive without morphing while user is scrolling
            window.addEventListener('scroll', () => {
                this.lastInteractionTime = performance.now();
                if (this.morphState === 'text') {
                    this.isIdle = false;
                    this.morphState = 'idle-grid';
                    this.resetToGrid();
                }
            }, { passive: true });

            // MutationObserver to watch data-theme changes on <html> and <body>
            const observer = new MutationObserver(() => {
                const newTheme = this.getInitialTheme();
                if (newTheme !== this.theme) {
                    this.setTheme(newTheme);
                }
            });
            observer.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme', 'class'] });
            observer.observe(document.body, { attributes: true, attributeFilter: ['data-theme', 'class'] });
        }

        setTheme(theme) {
            this.theme = theme;
            this.particles.forEach(p => {
                p.color = this.assignColor(p.isAccent);
                p.baseAlpha = p.isAccent ? 0.95 : (this.theme === 'dark' ? 0.85 : 0.78);
            });
        }

        assignColor(isAccent) {
            if (this.theme === 'dark') {
                if (!isAccent) {
                    // 80% Luminous Crisp White / Silver
                    const shades = ['#FFFFFF', '#F8FAFC', '#E2E8F0', '#CBD5E1', '#F1F5F9'];
                    return shades[Math.floor(Math.random() * shades.length)];
                } else {
                    // 20% Glowing Radiant Accents
                    const accents = ['#38BDF8', '#3186FF', '#10B981', '#F59E0B', '#FB7185', '#A855F7'];
                    return accents[Math.floor(Math.random() * accents.length)];
                }
            } else {
                // Light Theme (Default Luxury)
                if (!isAccent) {
                    // 80% Deep Obsidian & Charcoal Slate Dots
                    const darkShades = ['#0F172A', '#1E293B', '#334155', '#111827', '#020617'];
                    return darkShades[Math.floor(Math.random() * darkShades.length)];
                } else {
                    // 20% Vibrant Rich Accents
                    const lightAccents = ['#2563EB', '#1D4ED8', '#059669', '#D97706', '#E11D48', '#7C3AED', '#0891B2'];
                    return lightAccents[Math.floor(Math.random() * lightAccents.length)];
                }
            }
        }

        resize() {
            this.dpr = Math.min(window.devicePixelRatio || 1, 2);
            this.width = window.innerWidth;
            this.height = window.innerHeight;
            
            this.canvas.width = this.width * this.dpr;
            this.canvas.height = this.height * this.dpr;
            this.ctx.scale(this.dpr, this.dpr);

            this.canvas.style.width = this.width + 'px';
            this.canvas.style.height = this.height + 'px';
        }

        createGridParticles() {
            this.particles = [];
            const step = this.options.density;
            const cols = Math.floor(this.width / step);
            const rows = Math.floor(this.height / step);
            const offsetX = (this.width - cols * step) / 2;
            const offsetY = (this.height - rows * step) / 2;

            const maxParticles = window.innerWidth < 768 ? 1600 : 3800;
            let count = 0;

            for (let r = 0; r < rows && count < maxParticles; r++) {
                for (let c = 0; c < cols && count < maxParticles; c++) {
                    const ox = offsetX + c * step + (Math.random() - 0.5) * 2;
                    const oy = offsetY + r * step + (Math.random() - 0.5) * 2;
                    const isAccent = Math.random() < 0.22; // 22% colorful accents

                    this.particles.push({
                        x: ox + (Math.random() - 0.5) * 20,
                        y: oy + (Math.random() - 0.5) * 20,
                        originX: ox,
                        originY: oy,
                        targetX: ox,
                        targetY: oy,
                        vx: 0,
                        vy: 0,
                        size: isAccent ? (Math.random() * 1.5 + 2.0) : (Math.random() * 1.1 + 1.2),
                        isAccent: isAccent,
                        color: this.assignColor(isAccent),
                        baseAlpha: isAccent ? 0.95 : (this.theme === 'dark' ? 0.85 : 0.78),
                        inText: false
                    });
                    count++;
                }
            }
        }

        sampleText(text) {
            const offscreen = document.createElement('canvas');
            const octx = offscreen.getContext('2d');
            offscreen.width = this.width;
            offscreen.height = this.height;

            octx.clearRect(0, 0, this.width, this.height);
            octx.textAlign = 'center';
            octx.textBaseline = 'middle';

            const isMobile = this.width < 768;
            let fontSize = isMobile ? Math.min(this.width / (text.length * 0.65), 56) : Math.min(this.width / (text.length * 0.7), 115);
            if (text === 'IBO-TS') {
                fontSize = isMobile ? 76 : 160;
            }

            octx.font = `900 ${fontSize}px 'JetBrains Mono', 'Vazirmatn', -apple-system, sans-serif`;
            octx.fillStyle = '#000000';
            // Render text at 42% height so it floats majestically above fold
            octx.fillText(text, this.width / 2, this.height * 0.42);

            const imgData = octx.getImageData(0, 0, this.width, this.height).data;
            const targetPoints = [];
            const samplingStep = isMobile ? 6 : 5;

            for (let y = 0; y < this.height; y += samplingStep) {
                for (let x = 0; x < this.width; x += samplingStep) {
                    const idx = (y * this.width + x) * 4;
                    if (imgData[idx + 3] > 128) {
                        targetPoints.push({ x, y });
                    }
                }
            }

            // Shuffle target points for organic morphing assembly
            for (let i = targetPoints.length - 1; i > 0; i--) {
                const j = Math.floor(Math.random() * (i + 1));
                const temp = targetPoints[i];
                targetPoints[i] = targetPoints[j];
                targetPoints[j] = temp;
            }

            // Assign targets to particles
            for (let i = 0; i < this.particles.length; i++) {
                const p = this.particles[i];
                if (i < targetPoints.length) {
                    p.targetX = targetPoints[i].x;
                    p.targetY = targetPoints[i].y;
                    p.inText = true;
                } else {
                    p.targetX = p.originX;
                    p.targetY = p.originY;
                    p.inText = false;
                }
            }
        }

        resetToGrid() {
            for (let i = 0; i < this.particles.length; i++) {
                const p = this.particles[i];
                p.targetX = p.originX;
                p.targetY = p.originY;
                p.inText = false;
            }
        }

        animate() {
            const now = performance.now();

            // Idle check for typography morphing
            if (now - this.lastInteractionTime > this.options.morphIdleDelay) {
                if (!this.isIdle) {
                    this.isIdle = true;
                    this.lastMorphTime = now - this.options.morphCycleDelay + 1000;
                }

                if (now - this.lastMorphTime > this.options.morphCycleDelay) {
                    this.lastMorphTime = now;
                    this.currentTextIndex = (this.currentTextIndex + 1) % this.options.texts.length;
                    this.sampleText(this.options.texts[this.currentTextIndex]);
                    this.morphState = 'text';
                }
            } else {
                if (this.morphState !== 'idle-grid') {
                    this.resetToGrid();
                    this.morphState = 'idle-grid';
                }
            }

            // Clear canvas
            this.ctx.clearRect(0, 0, this.width, this.height);

            const mouseX = this.mouse.x;
            const mouseY = this.mouse.y;
            const mouseActive = this.mouse.active;
            const mouseRadius = this.options.mouseRadius;
            const mouseRadiusSq = mouseRadius * mouseRadius;
            const spring = this.options.springStrength;
            const damping = this.options.damping;
            const repulsion = this.options.repulsionForce;

            for (let i = 0; i < this.particles.length; i++) {
                const p = this.particles[i];

                // 1. Spring force to target
                const dx = p.targetX - p.x;
                const dy = p.targetY - p.y;
                p.vx += dx * spring;
                p.vy += dy * spring;

                // 2. Repulsion from cursor/touch point
                if (mouseActive) {
                    const mdx = p.x - mouseX;
                    const mdy = p.y - mouseY;
                    const distSq = mdx * mdx + mdy * mdy;

                    if (distSq < mouseRadiusSq && distSq > 0.001) {
                        const dist = Math.sqrt(distSq);
                        const force = (1 - dist / mouseRadius) * repulsion;
                        const angle = Math.atan2(mdy, mdx);
                        p.vx += Math.cos(angle) * force;
                        p.vy += Math.sin(angle) * force;
                    }
                }

                // 3. Friction & Movement integration
                p.vx *= damping;
                p.vy *= damping;
                p.x += p.vx;
                p.y += p.vy;

                // 4. Draw particle dot
                this.ctx.beginPath();
                this.ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                this.ctx.fillStyle = p.color;
                this.ctx.globalAlpha = p.inText ? 1.0 : p.baseAlpha;
                this.ctx.fill();
            }

            this.ctx.globalAlpha = 1.0;
            this.animationFrameId = requestAnimationFrame(() => this.animate());
        }

        destroy() {
            if (this.animationFrameId) {
                cancelAnimationFrame(this.animationFrameId);
            }
        }
    }

    return ParticleEngine;
}));
