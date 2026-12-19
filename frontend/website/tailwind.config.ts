import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#eef9ff",
          100: "#d7f1ff",
          200: "#b0e4ff",
          300: "#79d0ff",
          400: "#3bb6ff",
          500: "#1598f0",
          600: "#0679cd",
          700: "#0761a6",
          800: "#0c5188",
          900: "#104471",
          950: "#092a48",
        },
      },
      boxShadow: {
        panel: "0 20px 60px -30px rgba(8, 47, 73, 0.9)",
      },
    },
  },
  plugins: [],
};

export default config;
