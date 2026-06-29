/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    './index.html',
    './templates/index.html'
  ],
  theme: {
    extend: {
      colors: {
        'background': 'var(--bg-color)',
        'surface': 'var(--surface-color)',
        'primary': '#6366f1',
        'primary-hover': '#4f46e5',
        'accent-teal': '#2dd4bf',
        'accent-purple': '#a855f7',
        'accent-coral': '#f43f5e',
        'text-primary': 'var(--text-primary)',
        'text-secondary': 'var(--text-secondary)',
        'border': 'var(--border-color)',
      }
    },
  },
  plugins: [],
}