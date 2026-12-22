/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f9ff',
          100: '#e0f2fe',
          200: '#bae6fd',
          300: '#7dd3fc',
          400: '#38bdf8',
          500: '#0ea5e9',
          600: '#0284c7',
          700: '#0369a1',
          800: '#075985',
          900: '#0c4a6e',
          950: '#082f49',
        },
        trade: {
          profit: '#10b981',
          loss: '#ef4444',
          neutral: '#64748b',
          warning: '#f59e0b',
        }
      },
      fontFamily: {
        sans: ['Vazirmatn', 'Vazir', 'Inter', 'Outfit', 'Plus Jakarta Sans', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
    keyframes: {
      gradientShift: {
        '0%': { backgroundPosition: '0% 50%' },
        '50%': { backgroundPosition: '100% 50%' },
        '100%': { backgroundPosition: '0% 50%' },
      },
      pulseGlow: {
        '0%, 100%': { boxShadow: '0 0 15px rgba(2, 132, 199, 0.35)' },
        '50%': { boxShadow: '0 0 30px rgba(99, 102, 241, 0.6)' },
      },
      infiniteMarquee: {
        '0%': { transform: 'translateX(0)' },
        '100%': { transform: 'translateX(-50%)' },
      },
      fadeIn: {
        'from': { opacity: '0' },
        'to': { opacity: '1' },
      },
    },
    animation: {
      'gradient-flow': 'gradientShift 5s ease infinite',
      'gradient-fast': 'gradientShift 3s ease infinite',
      'pulse-glow': 'pulseGlow 3s infinite',
      'infinite-marquee': 'infiniteMarquee 38s linear infinite',
      'fade-in': 'fadeIn 0.25s ease-out forwards',
    },
  },
},
plugins: [],
}
