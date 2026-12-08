import { useSyncExternalStore } from "react";

/** Desktop has a side panel, tablet a drawer, phones a bottom sheet (ARCHITECTURE.md §4.4).
 * The widths match the media queries in Shell.module.css. */
export type Layout = "desktop" | "tablet" | "mobile";

const desktop = window.matchMedia("(min-width: 64rem)");
const tablet = window.matchMedia("(min-width: 48rem)");

function subscribe(onChange: () => void) {
  desktop.addEventListener("change", onChange);
  tablet.addEventListener("change", onChange);
  return () => {
    desktop.removeEventListener("change", onChange);
    tablet.removeEventListener("change", onChange);
  };
}

function current(): Layout {
  if (desktop.matches) return "desktop";
  return tablet.matches ? "tablet" : "mobile";
}

export function useLayout(): Layout {
  return useSyncExternalStore(subscribe, current);
}
