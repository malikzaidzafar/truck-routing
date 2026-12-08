import type { RefObject } from "react";

import { useHealth } from "../../api/hooks/useHealth";
import { usePlan } from "../../api/hooks/usePlan";
import { PlanSection } from "../../features/status/components/PlanSection";
import { TripForm } from "../../features/trip-form/components/TripForm";
import { useTripStore } from "../../state/tripStore";
import { ThemeToggle } from "../ThemeToggle";
import type { Snap } from "./sheet";
import { SheetVerdict } from "./SheetVerdict";
import styles from "./Shell.module.css";
import type { Layout } from "./useLayout";
import type { useSheet } from "./useSheet";

const STATUS_TEXT = {
  pending: "Waking the server",
  error: "Server unreachable",
  success: "Server ready",
} as const;

interface Props {
  layout: Layout;
  snap: Snap;
  sheetRef: RefObject<HTMLElement>;
  handleProps: ReturnType<typeof useSheet>["handleProps"];
  drawerOpen: boolean;
  closeRef: RefObject<HTMLButtonElement>;
  onClose: () => void;
}

/** The trip panel: a side panel on desktop, a drawer on tablets, a bottom sheet on phones. */
export function TripPanel(props: Props) {
  const { layout, snap, sheetRef, handleProps, drawerOpen, closeRef, onClose } = props;
  const health = useHealth();
  const editing = useTripStore((state) => state.editing);
  const plan = usePlan();
  const verdict = layout === "mobile" && !editing && !plan.isFetching ? plan.data : undefined;
  return (
    <section
      id="trip-panel"
      ref={sheetRef}
      className={styles.panel}
      data-open={drawerOpen}
      data-snap={snap}
      aria-labelledby="trip-title"
    >
      {layout === "mobile" && (
        <button
          type="button"
          className={styles.handle}
          aria-label={snap === "full" ? "Shrink the trip panel" : "Expand the trip panel"}
          {...handleProps}
        >
          <span className={styles.grip} />
        </button>
      )}
      <header className={styles.panelHeader}>
        <h1 id="trip-title" className={verdict ? styles.visuallyHidden : styles.title}>
          Weather-aware truck routing
        </h1>
        {verdict && <SheetVerdict plan={verdict} />}
        <ThemeToggle />
        {layout === "tablet" && (
          <button ref={closeRef} type="button" className={styles.quietButton} onClick={onClose}>
            Close
          </button>
        )}
      </header>
      <div className={styles.panelBody}>
        <p className={styles.intro} hidden={!editing}>
          Compare three routes by the wind, rain and snow your truck will meet on the way, at the
          hour it gets there.
        </p>
        <TripForm />
        <PlanSection />
        <p role="status" className={styles.status}>
          {STATUS_TEXT[health.status]}
        </p>
      </div>
    </section>
  );
}
