/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        surface: {
          900: '#0f172a',
          800: '#1e293b',
          700: '#334155',
          600: '#475569',
        },
        primary: {
          400: '#38bdf8',
          500: '#0ea5e9',
        },
        accent: {
          green: '#22c55e',
          red: '#ef4444',
          yellow: '#facc15',
        },
      },
    },
  },
  plugins: [],
};
