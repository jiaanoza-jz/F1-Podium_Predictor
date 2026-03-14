/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/**/*.{js,jsx,ts,tsx}", // Scan all React components
  ],
  theme: {
    extend: {
      // We will use these colors to style the app
      colors: {
        'f1-red': '#E10600',
        'f1-black': '#15151E',
        'f1-gray-dark': '#36363D',
        'f1-gray-light': '#9A9A9E',
      }
    },
  },
  plugins: [],
}