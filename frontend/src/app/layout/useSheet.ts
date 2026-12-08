import { type KeyboardEvent, type PointerEvent, useEffect, useRef, useState } from "react";

import { useTripStore } from "../../state/tripStore";
import { DRAG_THRESHOLD_PX, settle, type Snap, step } from "./sheet";

/** Where the sheet rests: open far enough to fill in the form, then down to the verdict
 * once a trip is planned, so the map shows too. */
const restingSnap = (editing: boolean): Snap => (editing ? "half" : "peek");

/** The phone bottom sheet: drag or tap the handle, or use the arrow keys. The drag moves
 * the sheet directly, so the panel doesn't re-render on every pointer move. */
export function useSheet() {
  const editing = useTripStore((state) => state.editing);
  const [snap, setSnap] = useState<Snap>(restingSnap(editing));
  const [wasEditing, setWasEditing] = useState(editing);
  if (wasEditing !== editing) {
    setWasEditing(editing);
    setSnap(restingSnap(editing));
  }
  const sheetRef = useRef<HTMLElement>(null);
  // Whatever was scrolled to while the sheet was open, the peek shows its top: the answer.
  useEffect(() => {
    if (snap === "peek" && sheetRef.current) sheetRef.current.scrollTop = 0;
  }, [snap]);
  const startY = useRef<number | null>(null);
  const dragged = useRef(false);

  const move = (dy: number | null) => {
    const sheet = sheetRef.current;
    if (!sheet) return;
    sheet.style.height = dy === null ? "" : `calc(var(--sheet-visible) - ${dy}px)`;
    sheet.toggleAttribute("data-dragging", dy !== null);
  };

  const handleProps = {
    onPointerDown: (event: PointerEvent<HTMLElement>) => {
      startY.current = event.clientY;
      dragged.current = false;
      event.currentTarget.setPointerCapture(event.pointerId);
    },
    onPointerMove: (event: PointerEvent<HTMLElement>) => {
      if (startY.current !== null) move(event.clientY - startY.current);
    },
    onPointerUp: (event: PointerEvent<HTMLElement>) => {
      if (startY.current === null) return;
      const dy = event.clientY - startY.current;
      startY.current = null;
      move(null);
      if (Math.abs(dy) >= DRAG_THRESHOLD_PX) {
        dragged.current = true;
        setSnap((from) => settle(from, dy));
      }
    },
    onPointerCancel: () => {
      startY.current = null;
      move(null);
    },
    // Taps and Enter/Space arrive here; a finished drag has already settled.
    onClick: () => {
      if (!dragged.current) setSnap((from) => settle(from, 0));
      dragged.current = false;
    },
    onKeyDown: (event: KeyboardEvent<HTMLElement>) => {
      if (event.key !== "ArrowUp" && event.key !== "ArrowDown") return;
      event.preventDefault();
      const direction = event.key === "ArrowUp" ? 1 : -1;
      setSnap((from) => step(from, direction));
    },
  };

  return { snap, sheetRef, handleProps };
}
