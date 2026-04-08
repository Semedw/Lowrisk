/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      boxShadow: {
        glass: '0 8px 30px rgba(0, 0, 0, 0.28)',
      },
      colors: {
        panel: 'rgba(17, 25, 40, 0.62)',
      },
    },
  },
  plugins: [],
}
