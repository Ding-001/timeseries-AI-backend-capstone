/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx}", // 移除 ts,tsx，因為你的項目使用 JavaScript
  ],
  theme: {
    extend: {},
  },
  plugins: [],
}