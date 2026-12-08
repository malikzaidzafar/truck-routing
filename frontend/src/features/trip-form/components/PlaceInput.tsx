import type { Place } from "../../../api/types";
import { usePlaceSearch } from "../hooks/usePlaceSearch";
import styles from "./TripForm.module.css";

interface Props {
  id: string;
  label: string;
  value: Place | null;
  onChange: (place: Place | null) => void;
  error?: string;
}

/** A US town, picked from the place search (ARIA combobox with a listbox popup). */
export function PlaceInput({ id, label, value, onChange, error }: Props) {
  const search = usePlaceSearch(value, onChange);
  const listId = `${id}-places`;
  const optionId = (index: number) => `${listId}-${index}`;
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <input
        id={id}
        className={styles.input}
        role="combobox"
        aria-autocomplete="list"
        aria-expanded={search.listOpen}
        aria-controls={listId}
        aria-activedescendant={
          search.listOpen && search.active >= 0 ? optionId(search.active) : undefined
        }
        aria-invalid={error ? true : undefined}
        aria-describedby={`${id}-status${error ? ` ${id}-error` : ""}`}
        autoComplete="off"
        spellCheck={false}
        placeholder="Town or city"
        value={search.text}
        onChange={(event) => search.onTextChange(event.target.value)}
        onKeyDown={search.onKeyDown}
        onBlur={search.onBlur}
      />
      <ul
        id={listId}
        role="listbox"
        aria-label={label}
        className={styles.listbox}
        hidden={!search.listOpen}
      >
        {search.options.map((place, index) => (
          <li
            key={place.label}
            id={optionId(index)}
            role="option"
            aria-selected={index === search.active}
            className={styles.option}
            // mousedown, not click: it lands before the input's blur closes the list.
            onMouseDown={(event) => {
              event.preventDefault();
              search.choose(place);
            }}
          >
            {place.label}
          </li>
        ))}
      </ul>
      <p id={`${id}-status`} className={styles.hint} aria-live="polite">
        {search.status}
      </p>
      {error && (
        <p id={`${id}-error`} className={styles.error}>
          {error}
        </p>
      )}
    </div>
  );
}
