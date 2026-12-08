/** The colour theme. index.html sets the first one before paint; this keeps it in step
 * with the system setting until the user picks one, which is remembered. */
import { create } from "zustand";

import type { Theme } from "../design/riskTokens";

const KEY = "theme";
const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

function saved(): Theme | null {
  try {
    const value = localStorage.getItem(KEY);
    return value === "light" || value === "dark" ? value : null;
  } catch {
    return null;
  }
}

function apply(theme: Theme) {
  document.documentElement.dataset.theme = theme;
}

interface ThemeState {
  theme: Theme;
  choose: (theme: Theme) => void;
}

export const useTheme = create<ThemeState>((set) => ({
  theme: saved() ?? (darkQuery.matches ? "dark" : "light"),
  choose: (theme) => {
    try {
      localStorage.setItem(KEY, theme);
    } catch {
      // Private windows can refuse storage; the choice still holds for this visit.
    }
    apply(theme);
    set({ theme });
  },
}));

apply(useTheme.getState().theme);
darkQuery.addEventListener("change", (event) => {
  if (saved()) return;
  const theme = event.matches ? "dark" : "light";
  apply(theme);
  useTheme.setState({ theme });
});
