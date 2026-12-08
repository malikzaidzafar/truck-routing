import { useEffect, useState } from "react";

const SHOWN_MS = 3000;
export type CopyState = "idle" | "copied" | "failed";

/** Copies the page's address, which holds the trip, and says how it went for a moment. */
export function useCopyLink() {
  const [state, setState] = useState<CopyState>("idle");
  useEffect(() => {
    if (state === "idle") return;
    const timer = setTimeout(() => setState("idle"), SHOWN_MS);
    return () => clearTimeout(timer);
  }, [state]);
  const copy = () =>
    navigator.clipboard.writeText(window.location.href).then(
      () => setState("copied"),
      () => setState("failed"),
    );
  return { state, copy };
}
