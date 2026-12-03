// E8: true when the viewport is phone/tablet width (matches globals.css @900px).

import { useSyncExternalStore } from "react";

const QUERY = "(max-width: 900px)";

function getSnapshot(): boolean {
  return typeof window !== "undefined" && window.matchMedia(QUERY).matches;
}

function subscribe(onStoreChange: () => void): () => void {
  const mq = window.matchMedia(QUERY);
  mq.addEventListener("change", onStoreChange);
  return () => mq.removeEventListener("change", onStoreChange);
}

/** False during SSR and the first paint; tracks matchMedia thereafter. */
export function useNarrowViewport(): boolean {
  return useSyncExternalStore(subscribe, getSnapshot, () => false);
}