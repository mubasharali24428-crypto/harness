"use client";

// Skip link + main landmark for marketing/auth pages outside AppShell (E8/E9 a11y).

import * as React from "react";
import { MAIN_CONTENT_ID, useSkipTarget } from "@/lib/focus";

export function PublicPageChrome({ children }: { children: React.ReactNode }) {
  const { skipHref, onSkipActivate } = useSkipTarget(MAIN_CONTENT_ID);
  return (
    <>
      <a className="skip-link" href={skipHref} onClick={onSkipActivate}>
        Skip to content
      </a>
      <main id={MAIN_CONTENT_ID} tabIndex={-1}>
        {children}
      </main>
    </>
  );
}