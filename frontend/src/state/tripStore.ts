/** The trip the driver asked for, and how far its plan has got. The plan itself is server
 * state and lives in TanStack Query, keyed by this trip. */
import { create } from "zustand";

import type { PrepareRequest } from "../api/types";

export type PlanStage = "routes" | "weather" | "scoring";

interface TripState {
  trip: PrepareRequest | null;
  /** Where the trip starts, for showing its departure in local time. */
  originTimeZone: string;
  stage: PlanStage;
  /** The form is open; once a trip is planned it folds into a summary. */
  editing: boolean;
  submit: (trip: PrepareRequest, originTimeZone: string) => void;
  setStage: (stage: PlanStage) => void;
  edit: () => void;
}

export const useTripStore = create<TripState>((set) => ({
  trip: null,
  originTimeZone: "UTC",
  stage: "routes",
  editing: true,
  submit: (trip, originTimeZone) => set({ trip, originTimeZone, stage: "routes", editing: false }),
  setStage: (stage) => set({ stage }),
  edit: () => set({ editing: true }),
}));
