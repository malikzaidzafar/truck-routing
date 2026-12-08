import { pounds } from "../../../lib/format";
import { formatLocal } from "../../../lib/time";
import { useTripStore } from "../../../state/tripStore";
import { type CopyState, useCopyLink } from "../hooks/useCopyLink";
import styles from "./TripForm.module.css";

const COPY_TEXT: Record<CopyState, string> = {
  idle: "",
  copied: "Link copied. Opening it plans this trip again.",
  failed: "Couldn't copy the link. Copy it from the address bar.",
};

/** The planned trip in one line, with a way back to the form and a link to share it. */
export function TripSummary() {
  const { trip, originTimeZone, edit } = useTripStore();
  const link = useCopyLink();
  if (!trip) return null;
  return (
    <div className={styles.summary}>
      <p className={styles.summaryRoute}>
        {trip.origin.label} to {trip.destination.label}
      </p>
      <p className={styles.hint}>
        Leaves {formatLocal(trip.departure, originTimeZone)} with {pounds(trip.cargo_lb)}, a
        checkpoint every {trip.interval_mi} mi
      </p>
      <div className={styles.summaryActions}>
        <button type="button" className={styles.change} onClick={edit}>
          Change trip
        </button>
        <button type="button" className={styles.change} onClick={link.copy}>
          Copy link
        </button>
      </div>
      <p role="status" className={styles.copyStatus}>
        {COPY_TEXT[link.state]}
      </p>
    </div>
  );
}
