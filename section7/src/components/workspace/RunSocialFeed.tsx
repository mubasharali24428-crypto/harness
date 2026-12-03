"use client";

import * as React from "react";
import type { RunSocialLine } from "@/lib/runSocialLines";

export function RunSocialFeed({ lines }: { lines: readonly RunSocialLine[] }) {
  if (lines.length === 0) return null;
  return (
    <ul className="ws-social-feed" data-testid="run-social-feed" aria-label="Who did what on this run">
      {lines.map((line) => (
        <li key={line.id} className="ws-social-line">
          <span className="ws-social-text">{line.text}</span>
          <time dateTime={line.ts ?? undefined} className="ws-social-time">
            {line.timeLabel}
          </time>
        </li>
      ))}
    </ul>
  );
}