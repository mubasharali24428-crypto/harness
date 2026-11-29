// E1(a) — React #418 guard (E0 audit finding 4). The prerendered HTML has no
// browser session, so a page that reads localStorage during render prints the
// signed-out branch on the server and the signed-in branch on the client.
// These pin that the server render of each affected route is the neutral
// loading state instead, which is also what a signed-in client renders first.
import { afterEach, describe, expect, it, vi } from "vitest";
import * as React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { useHydrated } from "@/hooks/useHydrated";
import { PhoneTriage } from "@/components/PhoneTriage";
import GovernanceSettingsPage from "../../app/settings/governance/page";
import IntegrationsSettingsPage from "../../app/settings/integrations/page";
import AccountSettingsPage from "../../app/settings/account/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: () => {} }),
  usePathname: () => "/",
}));

// Next compiles app/ pages with the automatic JSX runtime (no React import);
// this repo's vitest uses the classic runtime, so expose React for them here.
(globalThis as { React?: typeof React }).React = React;

afterEach(() => {
  vi.unstubAllGlobals();
});

function Probe() {
  return <span>{useHydrated() ? "client" : "server"}</span>;
}

describe("useHydrated", () => {
  it("is false in the server render", () => {
    expect(renderToStaticMarkup(<Probe />)).toBe("<span>server</span>");
  });
});

describe("routes that read the stored session render hydration-safe HTML", () => {
  it("/triage: loading, not the signed-out copy, and no fetch", () => {
    const f = vi.fn();
    vi.stubGlobal("fetch", f);
    const html = renderToStaticMarkup(<PhoneTriage />);
    expect(html).toContain('data-testid="loading-state"');
    expect(html).not.toContain("Sign in to see pending approvals.");
    expect(f).not.toHaveBeenCalled();
  });

  it("/triage: an explicit null token still shows the signed-out copy", () => {
    const html = renderToStaticMarkup(<PhoneTriage token={null} />);
    expect(html).toContain("Sign in to see pending approvals.");
  });

  it("/settings/governance: loading, not the signed-out alert", () => {
    const html = renderToStaticMarkup(<GovernanceSettingsPage />);
    expect(html).toContain("Loading your session");
    expect(html).not.toContain("Sign in to view organization governance.");
  });

  it("/settings/integrations: loading, not the signed-out alert", () => {
    const html = renderToStaticMarkup(<IntegrationsSettingsPage />);
    expect(html).toContain("Loading your session");
    expect(html).not.toContain("Sign in to manage integrations.");
  });

  it("/settings/account: the card is in the server HTML too (no token-gated subtree), save waits for the session", () => {
    const html = renderToStaticMarkup(<AccountSettingsPage />);
    expect(html).toContain("Approval rendering");
    expect(html).toMatch(/<button[^>]*disabled=""[^>]*>Saving…<\/button>|<button[^>]*aria-busy="true"[^>]*disabled=""/);
  });
});
