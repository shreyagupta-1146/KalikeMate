// One look for the whole app: calm "notebook + code editor" style.
// Fonts are local (no CDN), so the app still works offline: Latin letters use the rounded
// Nunito (bundled via @fontsource), Kannada falls through to Noto Sans Kannada / Nirmala UI / Tunga.
import { extendTheme } from "@chakra-ui/react";

const kannadaSans = `Nunito, "Noto Sans Kannada", "Nirmala UI", Tunga, "Segoe UI", system-ui, -apple-system, sans-serif`;

const theme = extendTheme({
  fonts: {
    heading: kannadaSans,
    body: kannadaSans,
    mono: `"Cascadia Code", "JetBrains Mono", Consolas, "Courier New", monospace`,
  },
  colors: {
    brand: {
      50: "#eef2ff", 100: "#e0e7ff", 200: "#c7d2fe", 300: "#a5b4fc", 400: "#818cf8",
      500: "#4f46e5", 600: "#4338ca", 700: "#3730a3", 800: "#312e81", 900: "#1e1b4b",
    },
    ink: { 900: "#0f172a", 800: "#1e293b", 700: "#334155" },
  },
  radii: { md: "0.5rem", lg: "0.75rem", xl: "1rem" },
  shadows: {
    sm: "0 1px 3px rgba(15,23,42,0.06)",
    md: "0 4px 14px rgba(15,23,42,0.07)",
    lg: "0 10px 28px rgba(15,23,42,0.08)",
  },
  styles: {
    global: {
      body: { bg: "#f7f6fc", color: "ink.900", lineHeight: 1.7 },
      // Kannada letters are tall: give lines a little more room
      "p, li": { lineHeight: 1.8 },
      "::selection": { bg: "yellow.200" },
    },
  },
  components: {
    // softer, friendlier shapes: pill buttons, rounder cards/inputs/dialogs, gentle shadows
    Button: { baseStyle: { borderRadius: "full", fontWeight: 700 } },
    Badge: { baseStyle: { borderRadius: "full", textTransform: "none", px: 2 } },
    Input: { defaultProps: { focusBorderColor: "brand.300" }, variants: { outline: { field: { borderRadius: "xl" } } } },
    Textarea: { defaultProps: { focusBorderColor: "brand.300" }, variants: { outline: { borderRadius: "xl" } } },
    Card: { baseStyle: { container: { borderRadius: "2xl", boxShadow: "0 4px 18px rgba(79,70,229,0.08)" } } },
    Modal: { baseStyle: { dialog: { borderRadius: "2xl" } } },
    AlertDialog: { baseStyle: { dialog: { borderRadius: "2xl" } } },
    Alert: { baseStyle: { container: { borderRadius: "xl" } } },
    Tooltip: { baseStyle: { borderRadius: "lg" } },
  },
});

export default theme;

// a faint graph-paper background for hero areas ("coding notebook")
export const gridBg = {
  backgroundImage:
    "linear-gradient(rgba(79,70,229,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(79,70,229,0.07) 1px, transparent 1px)",
  backgroundSize: "22px 22px",
};
