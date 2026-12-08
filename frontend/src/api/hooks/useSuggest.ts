import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { api } from "../client";

const DEBOUNCE_MS = 200;
const MIN_CHARS = 2;
const CACHE_MS = 60 * 60 * 1000;

/** US towns matching what's typed, after a short pause. A newer query supersedes and
 * cancels the one in flight. */
export function useSuggest(text: string, enabled: boolean) {
  const [query, setQuery] = useState(text.trim());
  useEffect(() => {
    const timer = setTimeout(() => setQuery(text.trim()), DEBOUNCE_MS);
    return () => clearTimeout(timer);
  }, [text]);
  return useQuery({
    queryKey: ["places", query],
    queryFn: ({ signal }) => api.suggest(query, signal),
    enabled: enabled && query.length >= MIN_CHARS,
    staleTime: CACHE_MS,
    placeholderData: keepPreviousData,
  });
}
