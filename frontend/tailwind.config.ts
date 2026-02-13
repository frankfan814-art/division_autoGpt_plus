import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        ink: "#0b0c10",
        ash: "#151826",
        shell: "#f4f1ea",
        ember: "#f97316",
        moss: "#1f7a5c",
        steel: "#8792a2",
      },
      boxShadow: {
        glow: "0 0 40px rgba(249, 115, 22, 0.25)",
        card: "0 16px 40px rgba(6, 8, 18, 0.2)",
      },
      backgroundImage: {
        "grid": "radial-gradient(circle at 1px 1px, rgba(255,255,255,0.15) 1px, transparent 0)",
      },
      fontFamily: {
        display: ["Sora", "ui-sans-serif", "system-ui"],
        body: ["IBM Plex Sans", "ui-sans-serif", "system-ui"],
        serif: ["IBM Plex Serif", "ui-serif", "serif"],
      },
    },
  },
  plugins: [],
};

export default config;
