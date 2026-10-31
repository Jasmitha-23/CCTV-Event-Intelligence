/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        background: '#070c1b',
        panel: '#0c1426',
        card: '#111a2e',
        'card-hover': '#16223e',
        border: 'rgba(162, 181, 218, 0.14)',
        'border-light': 'rgba(162, 181, 218, 0.24)',
        primary: {
          DEFAULT: '#6d7cff',
          hover: '#5b6cf7',
          dim: 'rgba(109, 124, 255, 0.16)',
        },
        aqua: {
          DEFAULT: '#51e0c3',
          dim: 'rgba(81, 224, 195, 0.14)',
        },
        amber: {
          DEFAULT: '#fbb040',
          dim: 'rgba(251, 176, 64, 0.14)',
        },
        critical: {
          DEFAULT: '#ff5e7e',
          dim: 'rgba(255, 94, 126, 0.14)',
        },
      },
      fontFamily: {
        sans: ['Outfit', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"DM Mono"', '"JetBrains Mono"', 'monospace'],
      },
      boxShadow: {
        'glow-primary': '0 0 24px rgba(109, 124, 255, 0.25)',
        'glow-aqua': '0 0 20px rgba(81, 224, 195, 0.25)',
        'glow-critical': '0 0 20px rgba(255, 94, 126, 0.25)',
      }
    },
  },
  plugins: [],
}

