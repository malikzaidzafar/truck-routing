import { NOTICE_TEXT } from "../model/stateMessages";
import styles from "./Status.module.css";

/** How this answer was made, when it differs from the usual (fallbacks, fewer routes). */
export function Notices({ notices }: { notices: string[] }) {
  const known = notices.filter((notice) => NOTICE_TEXT[notice]);
  if (!known.length) return null;
  return (
    <ul className={styles.notices} aria-label="About this plan">
      {known.map((notice) => (
        <li key={notice} className={styles.notice}>
          {NOTICE_TEXT[notice]}
        </li>
      ))}
    </ul>
  );
}
