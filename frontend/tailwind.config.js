/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', "system-ui", "sans-serif"],
      },
      boxShadow: {
        "gov-sm": "0 1px 2px rgba(15,23,42,.03), 0 8px 24px -16px rgba(15,23,42,.18)",
        "gov-md": "0 10px 30px -18px rgba(15,23,42,.28)",
      },
      transitionTimingFunction: {
        "gov": "cubic-bezier(0.16, 1, 0.3, 1)",
      },
    },
  },
  plugins: [],
};
