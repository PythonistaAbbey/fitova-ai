/** FITOVA AI Tailwind preset v0.1 */
module.exports = {
  theme: {
    extend: {
      colors: {
        fitova: {
          navy: "#0A1423",
          mint: { DEFAULT: "#64E6CE", ink: "#0F766E" },
          gold: { DEFAULT: "#D4AF37", ink: "#8A6D12" },
          pearl: "#F8FAFC",
        },
      },
      fontFamily: {
        display: ["var(--font-sora)", "Sora", "ui-sans-serif", "system-ui"],
        sans: ["var(--font-manrope)", "Manrope", "ui-sans-serif", "system-ui"],
      },
      borderRadius: { input: "8px", button: "14px", panel: "20px" },
      transitionTimingFunction: { fitova: "cubic-bezier(0.2, 0.8, 0.2, 1)" },
    },
  },
};
