import { useEffect } from "react";

import type { Plan } from "../../api/types";
import { togglePlay } from "../../features/time-dock/hooks/usePlayback";
import { useSelection } from "../../state/selectionStore";
import { useTimeStore } from "../../state/timeStore";

export const SHORTCUTS = [
  { keys: ["A", "B", "C"], action: "Show that route" },
  { keys: ["[", "]"], action: "Step the forecast hour back or forward" },
  { keys: ["P"], action: "Play or pause the forecast" },
] as const;

/** Fields where a letter is text, not a shortcut. Sliders and radios take no letters. */
const TYPING = "input:not([type=range]):not([type=radio]), textarea, select, [contenteditable]";

/** The shortcuts in ``SHORTCUTS``, while a plan is shown. */
export function useShortcuts(plan: Plan | undefined) {
  useEffect(() => {
    if (!plan) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return;
      if (event.target instanceof Element && event.target.closest(TYPING)) return;
      const key = event.key.toUpperCase();
      const route = plan.routes.find((r) => r.id === key);
      const { hour, setHour } = useTimeStore.getState();
      if (route) useSelection.getState().select(route.id);
      else if (key === "[" || key === "]") setHour(hour + (key === "]" ? 1 : -1));
      else if (key === "P") togglePlay();
      else return;
      event.preventDefault();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [plan]);
}
