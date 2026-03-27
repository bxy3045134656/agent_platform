/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', '-apple-system', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        bg: {
          primary: '#0a0a0f',
          secondary: '#12121a',
          card: '#1a1a25',
          elevated: '#252535',
        },
        border: {
          DEFAULT: '#2a2a3a',
          active: '#4a4aff',
        },
        accent: {
          blue: '#4a6aff',
          purple: '#8a4aff',
          cyan: '#4af0ff',
          green: '#4aff8a',
          orange: '#ff8a4a',
          pink: '#ff4a8a',
          yellow: '#ffdd4a',
        },
      },
      animation: {
        'pulse-dot': 'pulse-dot 2s infinite',
        'fade-in-up': 'fadeInUp 0.3s ease',
        'slide-in': 'slideIn 0.3s ease',
        'typing': 'typing 1.4s infinite',
        'scan': 'scan 2s linear infinite',
        'shimmer': 'shimmer 1.5s',
        'float': 'float 3s ease-in-out infinite',
      },
      keyframes: {
        'pulse-dot': {
          '0%, 100%': { boxShadow: '0 0 0 0 rgba(74, 255, 138, 0.4)' },
          '50%': { boxShadow: '0 0 0 6px rgba(74, 255, 138, 0)' },
        },
        fadeInUp: {
          from: { opacity: '0', transform: 'translateY(8px)' },
          to: { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          from: { transform: 'translateX(100%)', opacity: '0' },
          to: { transform: 'translateX(0)', opacity: '1' },
        },
        scan: {
          '0%': { transform: 'scaleX(0)', transformOrigin: 'left' },
          '50%': { transform: 'scaleX(1)', transformOrigin: 'left' },
          '51%': { transformOrigin: 'right' },
          '100%': { transform: 'scaleX(0)', transformOrigin: 'right' },
        },
        shimmer: {
          to: { transform: 'translateX(100%)' },
        },
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-6px)' },
        },
      },
    },
  },
  plugins: [],
}
