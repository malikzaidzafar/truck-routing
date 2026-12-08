/** The slider: which hour of the next 48 is shown, whether it plays, and which weather
 * layer the heatmap draws. Map layers read ``hour`` through ``subscribe`` outside React,
 * so scrubbing re-renders nothing in the panel. */
import { create } from "zustand";

export const LAST_HOUR = 48; // Brief: "0–48 hour forecast slider"
export type HeatLayer = "risk" | "wind" | "rain" | "snow" | "off";

interface TimeState {
  hour: number;
  playing: boolean;
  layer: HeatLayer;
  setHour: (hour: number) => void;
  setPlaying: (playing: boolean) => void;
  setLayer: (layer: HeatLayer) => void;
}

const clamp = (hour: number) => Math.min(Math.max(Math.round(hour), 0), LAST_HOUR);

export const useTimeStore = create<TimeState>((set) => ({
  hour: 0,
  playing: false,
  layer: "risk",
  setHour: (hour) => set({ hour: clamp(hour) }),
  setPlaying: (playing) => set({ playing }),
  setLayer: (layer) => set({ layer }),
}));
