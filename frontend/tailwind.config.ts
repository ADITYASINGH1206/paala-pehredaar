import type { Config } from 'tailwindcss';

export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Mukta', 'Noto Sans Devanagari', 'system-ui', 'sans-serif'],
        display: ['Fraunces', 'Georgia', 'serif'],
      },
      colors: {
        soil: '#FAF8F4',
        night: {
          700: '#1E2A4D',
          800: '#141D3A',
          900: '#0C1430',
          950: '#060A1C',
        },
        ice: {
          200: '#C7EBFF',
          300: '#9BDCFF',
          400: '#6CC7F5',
        },
        moon: '#F6E7B8',
        guard: {
          50: '#F0FDF4',
          100: '#DCFCE7',
          700: '#15803D',
          800: '#166534',
          900: '#14532D',
        },
        frost: {
          50: '#FEF2F2',
          100: '#FEE2E2',
          600: '#DC2626',
          700: '#B91C1C',
        },
        watch: {
          50: '#FFFBEB',
          100: '#FEF3C7',
          600: '#D97706',
          700: '#B45309',
        },
      },
      keyframes: {
        twinkle: { '0%,100%': { opacity: '0.25' }, '50%': { opacity: '1' } },
        drift: {
          '0%': { transform: 'translateY(-10vh) rotate(0deg)', opacity: '0' },
          '10%': { opacity: '0.9' },
          '100%': { transform: 'translateY(110vh) rotate(360deg)', opacity: '0' },
        },
        floaty: { '0%,100%': { transform: 'translateY(0)' }, '50%': { transform: 'translateY(-8px)' } },
        wave: { '0%,100%': { transform: 'scaleY(0.35)' }, '50%': { transform: 'scaleY(1)' } },
        rise: { from: { opacity: '0', transform: 'translateY(14px)' }, to: { opacity: '1', transform: 'none' } },
        pulseRing: {
          '0%': { boxShadow: '0 0 0 0 rgba(108,199,245,0.55)' },
          '100%': { boxShadow: '0 0 0 14px rgba(108,199,245,0)' },
        },
        dash: { to: { strokeDashoffset: '-24' } },
        stamp: {
          '0%': { opacity: '0', transform: 'scale(1.8) rotate(-14deg)' },
          '60%': { opacity: '1', transform: 'scale(0.94) rotate(-5deg)' },
          '100%': { opacity: '1', transform: 'scale(1) rotate(-6deg)' },
        },
        shimmer: { '0%': { backgroundPosition: '-200% 0' }, '100%': { backgroundPosition: '200% 0' } },
        fill: { from: { transform: 'scaleX(0)' }, to: { transform: 'scaleX(1)' } },
      },
      animation: {
        twinkle: 'twinkle 3s ease-in-out infinite',
        drift: 'drift linear infinite',
        floaty: 'floaty 6s ease-in-out infinite',
        wave: 'wave 1s ease-in-out infinite',
        rise: 'rise 0.6s ease-out both',
        pulseRing: 'pulseRing 1.8s ease-out infinite',
        dash: 'dash 1.2s linear infinite',
        stamp: 'stamp 0.45s cubic-bezier(.2,.9,.3,1.3) both',
        shimmer: 'shimmer 2.2s linear infinite',
      },
    },
  },
  plugins: [],
} satisfies Config;
