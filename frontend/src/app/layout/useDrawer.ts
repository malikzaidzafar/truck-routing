import { useEffect, useRef, useState } from "react";

/** The tablet drawer: open on load, so the first screen shows the trip form, and again
 * for the verdict once a trip is planned, until the driver closes it to see the map. Focus
 * moves into it when it opens and back to the toggle when it closes; Escape closes it. */
export function useDrawer() {
  const [open, setOpen] = useState(true);
  const toggleRef = useRef<HTMLButtonElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  // Starts as it is, so a drawer open on load doesn't pull focus into itself.
  const wasOpen = useRef(true);

  useEffect(() => {
    if (open && !wasOpen.current) closeRef.current?.focus();
    else if (!open && wasOpen.current) toggleRef.current?.focus();
    wasOpen.current = open;
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  return { open, toggleRef, closeRef, show: () => setOpen(true), close: () => setOpen(false) };
}
