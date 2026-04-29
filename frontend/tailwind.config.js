/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        mist: "#f2f7f5",
        mint: "#cae8dd",
        pine: "#1e3a3a",
        clay: "#9bb9ac",
        rose: "#f7ddd4",
      },
      fontFamily: {
        sans: ["Manrope", "ui-sans-serif", "sans-serif"],
        serif: ["Cormorant Garamond", "ui-serif", "serif"],
      },
      boxShadow: {
        calm: "0 20px 40px rgba(20, 63, 62, 0.12)",
      },
    },
  },
  plugins: [],
};

