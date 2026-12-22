/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    screens: {
      xs: '480px',
      sm: '768px',
      md: '1024px',
      lg: '1440px',
      xl: '1920px',
    },
    extend: {
      colors: {
        base: '#0B0F14',
        surface: '#121820',
        elevated: '#1A2230',
        line: '#263141',
        primary: '#F4F7FA',
        secondary: '#94A3B8',
        brand: '#4F8CFF',
        trade: {
          profit: '#16C784',
          loss: '#EA3943',
          neutral: '#94A3B8',
          warning: '#F0B429',
        },
      },
      fontFamily: {
        sans: ['Vazirmatn', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
};
