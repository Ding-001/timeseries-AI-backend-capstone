/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}", // Remove ts,tsx, because the project uses JavaScript
  ],
  darkMode: 'class', // Enable class strategy for dark mode
  theme: {
    extend: {
      colors: {
        // Tech-inspired deep blue
        'tech-blue': {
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
        // Tech-inspired cyan
        'tech-cyan': {
          50: '#ecfeff',
          100: '#cffafe',
          200: '#a5f3fc',
          300: '#67e8f9',
          400: '#22d3ee',
          500: '#06b6d4',
          600: '#0891b2',
          700: '#0e7490',
          800: '#155e75',
          900: '#164e63',
          950: '#083344',
        },
        // Dark background
        'tech-dark': {
          50: '#f8fafc',
          100: '#f1f5f9',
          200: '#e2e8f0',
          300: '#cbd5e1',
          400: '#94a3b8',
          500: '#64748b',
          600: '#475569',
          700: '#334155',
          800: '#1e293b',
          900: '#0f172a',
          950: '#020617',
        },
      },
      backgroundImage: {
        'tech-gradient': 'linear-gradient(135deg, #0ea5e9 0%, #22d3ee 100%)',
        'tech-gradient-dark': 'linear-gradient(135deg, #0c4a6e 0%, #164e63 100%)',
        'tech-glow': 'radial-gradient(circle at center, rgba(6,182,212,0.3) 0%, rgba(6,182,212,0.1) 50%, transparent 70%)',
      },
      backdropBlur: {
        xs: '2px',
        sm: '4px',
        md: '8px',
        lg: '16px',
        xl: '24px',
      },
      boxShadow: {
        'tech-glow': '0 0 20px rgba(6,182,212,0.3)',
        'tech-glow-hover': '0 0 30px rgba(6,182,212,0.5)',
        'tech-inner': 'inset 0 2px 4px rgba(6,182,212,0.1)',
        'tech-card': '0 8px 32px rgba(0,0,0,0.12), 0 2px 6px rgba(0,0,0,0.08)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'glow': 'glow 2s ease-in-out infinite alternate',
        'float': 'float 3s ease-in-out infinite',
      },
      keyframes: {
        glow: {
          '0%': { boxShadow: '0 0 20px rgba(6,182,212,0.3)' },
          '100%': { boxShadow: '0 0 30px rgba(6,182,212,0.6)' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-10px)' },
        },
      },
    },
  },
  plugins: [],
}