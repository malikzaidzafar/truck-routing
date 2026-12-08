import { type KeyboardEvent, useState } from "react";

import { useSuggest } from "../../../api/hooks/useSuggest";
import type { Place } from "../../../api/types";

/** A place combobox: typing searches, arrows move through the list, Enter or a click
 * picks. Only a picked place counts; editing the text clears it. */
export function usePlaceSearch(value: Place | null, onChange: (place: Place | null) => void) {
  const [draft, setDraft] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const text = draft ?? value?.label ?? "";
  const typing = draft !== null;
  const suggest = useSuggest(text, typing);
  const options = typing ? (suggest.data ?? []) : [];
  const listOpen = open && options.length > 0;

  const choose = (place: Place) => {
    onChange(place);
    setDraft(null);
    setOpen(false);
    setActive(-1);
  };

  const status = !typing
    ? ""
    : suggest.isError
      ? "Place search isn't answering. Try again in a moment."
      : suggest.isFetching && !suggest.data
        ? "Searching"
        : suggest.data && options.length === 0
          ? "No US town matches that name."
          : "";

  return {
    text,
    options,
    active,
    listOpen,
    status,
    choose,
    onTextChange: (next: string) => {
      setDraft(next);
      if (value) onChange(null);
      setOpen(true);
      setActive(-1);
    },
    onKeyDown: (event: KeyboardEvent) => {
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        event.preventDefault();
        setOpen(true);
        const step = event.key === "ArrowDown" ? 1 : -1;
        setActive((index) => Math.min(Math.max(index + step, 0), options.length - 1));
      } else if (event.key === "Enter" && listOpen) {
        event.preventDefault();
        const place = options[active] ?? options[0];
        if (place) choose(place);
      } else if (event.key === "Escape") {
        setOpen(false);
      }
    },
    onBlur: () => setOpen(false),
  };
}
