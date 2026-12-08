import { lazy, Suspense } from "react";

import { Legend } from "../features/map/components/Legend";
import { SimulatedBanner } from "../features/status/components/SimulatedBanner";
import { TimeDock } from "../features/time-dock/components/TimeDock";
import { ErrorBoundary } from "./ErrorBoundary";
import styles from "./layout/Shell.module.css";
import { TripPanel } from "./layout/TripPanel";
import { useDrawer } from "./layout/useDrawer";
import { useLayout } from "./layout/useLayout";
import { useSheet } from "./layout/useSheet";

// MapLibre is most of the bundle; the shell paints first and the map follows.
const MapView = lazy(() =>
  import("../features/map/components/MapView").then((module) => ({ default: module.MapView })),
);

export function App() {
  const layout = useLayout();
  const { open, toggleRef, closeRef, show, close } = useDrawer();
  const { snap, sheetRef, handleProps } = useSheet();
  return (
    <div className={styles.shell}>
      <TripPanel
        layout={layout}
        snap={snap}
        sheetRef={sheetRef}
        handleProps={handleProps}
        drawerOpen={open}
        closeRef={closeRef}
        onClose={close}
      />
      {layout === "tablet" && open && (
        <button
          type="button"
          tabIndex={-1}
          className={styles.scrim}
          aria-label="Close the trip panel"
          onClick={close}
        />
      )}
      <main className={styles.map} aria-label="Map">
        <ErrorBoundary
          fallback={
            <p className={styles.mapFailed}>
              The map couldn&apos;t load in this browser. The plan and the checkpoint table in the
              panel still work.
            </p>
          }
        >
          <Suspense fallback={null}>
            <MapView />
          </Suspense>
        </ErrorBoundary>
        <Legend />
        <SimulatedBanner />
        {/* The panel's own h1 is hidden with the closed drawer; a page needs one. */}
        {layout === "tablet" && !open && (
          <h1 className={styles.visuallyHidden}>Weather-aware truck routing</h1>
        )}
        {layout === "tablet" && (
          <button
            ref={toggleRef}
            type="button"
            className={styles.drawerToggle}
            aria-expanded={open}
            aria-controls="trip-panel"
            onClick={show}
          >
            Trip
          </button>
        )}
      </main>
      <TimeDock />
    </div>
  );
}
