import styles from "./layout/Shell.module.css";
import { useTheme } from "./theme";

export function ThemeToggle() {
  const { theme, choose } = useTheme();
  const dark = theme === "dark";
  return (
    <button
      type="button"
      className={styles.quietButton}
      aria-pressed={dark}
      onClick={() => choose(dark ? "light" : "dark")}
    >
      Dark theme
    </button>
  );
}
