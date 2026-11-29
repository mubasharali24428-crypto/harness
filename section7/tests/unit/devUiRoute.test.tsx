// E1(d) — /dev/ui is a development reference only. A production build must
// answer 404 (notFound) so the specimen page never reaches a customer; a dev
// build renders the gallery.
import { afterEach, describe, expect, it, vi } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";

vi.mock("next/navigation", async (importOriginal) => ({
  ...(await importOriginal<typeof import("next/navigation")>()),
  usePathname: () => "/dev/ui",
}));

// app/ pages use Next's automatic JSX runtime; this repo's vitest is classic.
(globalThis as { React?: typeof React }).React = React;

import DevUiPage, { generateMetadata } from "../../app/dev/ui/page";

afterEach(() => {
  vi.unstubAllEnvs();
});

describe("/dev/ui", () => {
  it("is 404 in a production build", () => {
    vi.stubEnv("NODE_ENV", "production");
    let digest = "";
    try {
      DevUiPage();
    } catch (err) {
      digest = String((err as { digest?: string }).digest ?? err);
    }
    expect(digest).toMatch(/404/);
    expect(generateMetadata()).toEqual({}); // the 404 page carries no gallery title
  });

  it("renders the gallery in development", () => {
    vi.stubEnv("NODE_ENV", "development");
    const html = renderToStaticMarkup(<DevUiPage />);
    expect(html).toContain("<h1");
    expect(html).toContain("Design system");
    for (const heading of ["Tokens", "Button and IconButton", "Input, Textarea, Select", "Checkbox and Switch", "Tabs and TabNav", "Tooltip, Popover, DropdownMenu", "Sheet, Modal, Toast", "Badge, Pill, Kbd, Skeleton", "Loading, empty, error, notice", "Card and Table"]) {
      expect(html, heading).toContain(heading);
    }
    expect(html).toContain('aria-live="polite"'); // the toast region
  });
});
