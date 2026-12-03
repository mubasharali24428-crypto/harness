import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PublicPageChrome } from "./PublicPageChrome";
import { MAIN_CONTENT_ID } from "@/lib/focus";

describe("PublicPageChrome", () => {
  it("renders skip link and main landmark", () => {
    const html = renderToStaticMarkup(
      <PublicPageChrome>
        <p>Body</p>
      </PublicPageChrome>,
    );
    expect(html).toContain('class="skip-link"');
    expect(html).toContain(`id="${MAIN_CONTENT_ID}"`);
    expect(html).toContain("Skip to content");
  });
});