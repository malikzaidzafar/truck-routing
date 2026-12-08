/** Bottom sheet snap points, smallest first. */
export const SNAPS = ["peek", "half", "full"] as const;
export type Snap = (typeof SNAPS)[number];

/** A drag shorter than this is a tap. */
export const DRAG_THRESHOLD_PX = 40;

/** Where the sheet settles after a drag of ``dy`` pixels (negative is up). A tap
 * toggles between peek and half. */
export function settle(from: Snap, dy: number): Snap {
  const index = SNAPS.indexOf(from);
  if (Math.abs(dy) < DRAG_THRESHOLD_PX) return from === "peek" ? "half" : "peek";
  const next = dy < 0 ? index + 1 : index - 1;
  return SNAPS[Math.min(Math.max(next, 0), SNAPS.length - 1)] ?? from;
}

/** One step up or down, for the keyboard. */
export function step(from: Snap, direction: 1 | -1): Snap {
  const index = Math.min(Math.max(SNAPS.indexOf(from) + direction, 0), SNAPS.length - 1);
  return SNAPS[index] ?? from;
}
