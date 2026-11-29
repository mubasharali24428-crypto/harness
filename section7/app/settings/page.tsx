"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import AppShell from "@/components/AppShell";
import { connectGithub, getGithubConnection, type GithubConnection } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { Badge, Button, LoadingState, Notice } from "@/components/ui";

function SettingsInner() {
  const params = useSearchParams();
  const [conn, setConn] = useState<GithubConnection | null>(null);
  const [error, setError] = useState<string | null>(
    params.get("error") ? `GitHub connect failed (${params.get("error")})` : null,
  );
  const [busy, setBusy] = useState(false);

  const refresh = useCallback(() => {
    const token = getToken();
    if (!token) return;
    getGithubConnection(token)
      .then(setConn)
      .catch((e: unknown) => setError(String((e as Error)?.message ?? e)));
  }, []);

  useEffect(() => {
    // Clean ?connected=/?error= off the URL so refreshes don't re-show the banner.
    if (params.get("connected") || params.get("error")) {
      window.history.replaceState({}, "", "/settings");
    }
    refresh();
  }, [params, refresh]);

  const onConnect = async () => {
    const token = getToken();
    if (!token) return;
    setBusy(true);
    try {
      await connectGithub(token); // navigates away to github.com
    } catch (e) {
      setError(String((e as Error)?.message ?? e));
      setBusy(false);
    }
  };

  return (
    <AppShell active="/settings">
      <h1>Settings</h1>

      {/* M12-G10: project rules editor (.cursorrules equivalent) lives here */}
      <p style={{ marginBottom: 16 }}>
        <a href="/settings/project">Project rules →</a>{" "}
        <span className="text-sm text-muted">
          conventions every agent plan must honor
        </span>
      </p>

      {params.get("connected") && !error && (
        <Notice tone="success" role="status" style={{ marginBottom: 16 }}>
          GitHub connected as {params.get("connected")}
        </Notice>
      )}
      {error && (
        <Notice tone="danger" role="alert" style={{ marginBottom: 16 }}>
          {error}
        </Notice>
      )}

      <section style={{ maxWidth: 520 }}>
        <h2 style={{ marginTop: 0 }}>Workspace</h2>
        <ul className="text-sm text-muted" style={{ lineHeight: 2, paddingLeft: 18 }}>
          <li><a href="/settings/team">Team &amp; invites</a></li>
          <li><a href="/settings/governance">Organization governance</a></li>
          <li><a href="/settings/notifications">Notifications (inbox, email, quiet hours)</a></li>
          <li><a href="/settings/models">Models &amp; reasoning</a></li>
          <li><a href="/settings/keys">API keys (BYO providers)</a></li>
          <li><a href="/settings/integrations">Integrations &amp; webhooks</a></li>
          <li><a href="/settings/billing">Billing &amp; plan</a></li>
          <li><a href="/settings/account">Your account (approval rendering, erase)</a></li>
          <li><a href="/onboarding">Onboarding checklist</a></li>
        </ul>
      </section>

      <section style={{ maxWidth: 520 }}>
        <h2 style={{ marginTop: 0 }}>GitHub connection</h2>
        <p className="text-sm text-muted">
          Connect your GitHub account so agents can read repos, push branches and
          open draft pull requests on your behalf. Tokens are stored encrypted at
          rest and are never displayed again.
        </p>

        {conn === null ? (
          <LoadingState label="Loading the GitHub connection…" rows={1} />
        ) : conn.connected ? (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "12px 14px",
              border: "1px solid var(--border)",
              borderRadius: 8,
            }}
          >
            <Badge tone="success">Connected</Badge>
            <span>@{conn.login}</span>
            <span className="text-sm text-muted">
              scopes: {conn.scopes.join(", ") || "—"}
            </span>
          </div>
        ) : (
          <div
            style={{
              display: "flex",
              alignItems: "center",
              gap: 12,
              padding: "12px 14px",
              border: "1px solid var(--border)",
              borderRadius: 8,
            }}
          >
            <Badge tone="warning">Not connected</Badge>
            <Button loading={busy} loadingText="Redirecting…" onClick={onConnect}>
              Connect GitHub
            </Button>
          </div>
        )}
      </section>
    </AppShell>
  );
}

export default function SettingsPage() {
  return (
    <Suspense fallback={<div style={{ padding: 24, color: "var(--muted)" }}>Loading…</div>}>
      <SettingsInner />
    </Suspense>
  );
}
