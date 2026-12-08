import styles from "./ShortcutList.module.css";
import { SHORTCUTS } from "./useShortcuts";

/** The keyboard shortcuts, folded away; hidden on touch screens, which have no keys. */
export function ShortcutList() {
  return (
    <details className={styles.shortcuts}>
      <summary className={styles.summary}>Keyboard shortcuts</summary>
      <dl className={styles.list}>
        {SHORTCUTS.map(({ keys, action }) => (
          <div key={action} className={styles.row}>
            <dt>
              {keys.map((key) => (
                <kbd key={key} className={styles.key}>
                  {key}
                </kbd>
              ))}
            </dt>
            <dd className={styles.action}>{action}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
