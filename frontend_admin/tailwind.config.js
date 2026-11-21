/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          navy: '#0F172A',
          slate: '#1E293B',
          blue: '#2563EB',
          indigo: '#4F46E5',
          gold: '#F59E0B',
        }
      }
    },
  },
  plugins: [],
}
