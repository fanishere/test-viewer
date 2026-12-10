import { createTheme } from "@mui/material/styles";

/** Shared MUI theme (SHU-153 §5).
 *
 * MUI is only consumed by Pagination + CssBaseline here. Palette entries
 * carry real hexes because MUI computes contrast from them (its own
 * color math cannot parse var()); those are the MUI-facing token home.
 * Anything the plain-element side also styles is owned by the
 * --tv-* vars in app/globals.css and referenced below as var(--tv-…),
 * so every mockup value has exactly one writable home.
 */
const ink = "#16181d";
const cardBg = "#ffffff";
const pageBg = "#f4f5f7";
const border = "#d8dbe1";

export const theme = createTheme({
  palette: {
    mode: "light",
    text: { primary: ink, secondary: "#535a66" },
    background: { default: pageBg, paper: cardBg },
    primary: { main: "#1d4ed8" },
    error: { main: "#b42318" },
    success: { main: "#146c43" },
    divider: border,
  },
  typography: {
    fontFamily: "var(--font-inter), Inter, system-ui, -apple-system, sans-serif",
  },
  components: {
    MuiPagination: {
      styleOverrides: {
        // Mockup nav: number buttons in a 6px-gap wrapped row.
        root: {
          "& ul": {
            display: "flex",
            flexWrap: "wrap",
            gap: "6px",
            listStyle: "none",
            margin: 0,
            padding: 0,
          },
        },
      },
    },
    MuiPaginationItem: {
      styleOverrides: {
        // Mockup buttons: 44px touch targets, 6px radius, hairline border,
        // solid blue selected state. Nested two-class selectors so these
        // outrank MUI's variant classes regardless of emotion's order.
        // Only the item types we actually render: page numbers, the
        // prev/next text labels, and the … ellipses of the compact window.
        root: {
          "&.MuiPaginationItem-page, &.MuiPaginationItem-previousNext, &.MuiPaginationItem-ellipsis":
            {
              minWidth: "44px",
              minHeight: "44px",
              height: "44px",
              padding: "0 12px",
              borderRadius: "6px",
              border: "1px solid var(--tv-button-border)",
              backgroundColor: "var(--tv-card-bg)",
              color: "var(--tv-ink)",
              fontSize: "0.875rem",
              fontWeight: 400,
              "&:hover": { backgroundColor: "var(--tv-card-bg)" },
              "&.Mui-selected": {
                backgroundColor: "var(--tv-link)",
                borderColor: "var(--tv-link)",
                color: "#ffffff",
                "&:hover": { backgroundColor: "var(--tv-link)" },
              },
              "&.Mui-disabled": {
                backgroundColor: "var(--tv-card-bg)",
                borderColor: "var(--tv-button-border)",
                color: "rgba(22, 24, 29, 0.4)",
              },
            },
        },
        // Prev/next render text labels ("Previous"/"Next") through the
        // icon slot — keep them at button font size, not icon size.
        icon: { fontSize: "0.875rem" },
      },
    },
  },
});
