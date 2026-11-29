// useHydrated — false during the server prerender AND the first client render,
// true once React has hydrated. Pages that read the browser session
// (localStorage via loadSession/getToken) must gate those reads on it: reading
// storage during render makes the client's first render differ from the
// prerendered HTML, which is React error #418 (E0 audit finding 4 on
// /settings/governance, /settings/integrations, /triage).
//
// useSyncExternalStore with a constant client snapshot needs no effect and no
// extra state: React uses getServerSnapshot while hydrating, then re-renders
// with the client snapshot.

import { useSyncExternalStore } from "react";

const subscribe = () => () => {};

export function useHydrated(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
}
