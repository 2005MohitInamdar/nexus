/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{html,ts}",
  ],
  theme: {
    extend: {
      colors: {
        'background': '#0B1120',
        'surface': '#111827',
        'primary': '#38BDF8',
        'accent': '#A78BFA',
        'text-primary': '#0f1f40ff',
        'text-muted': '#9CA3AF',
        'border': '#1F2937',
        'success': '#22C55E',
        'error': '#F87171',
      },
      fontFamily: {
        'sans': ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}