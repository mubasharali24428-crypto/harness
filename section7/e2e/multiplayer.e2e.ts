import { test, expect, type Page } from "@playwright/test";
import { readOtpFromLog } from "./support";

const orch = process.env.E2E_ORCH_URL ?? "http://localhost:8104";

/** Real HTTP call to the orchestrator as the user signed in on `page` (token read from the app's own session). */
async function api(page: Page, method: string, path: string, data?: object) {
  const token = await page.evaluate(() => (JSON.parse(localStorage.getItem("harness.session") ?? "null") as { token?: string } | null)?.token ?? "");
  expect(token).not.toBe("");
  const res = await page.request.fetch(`${orch}/api/v1/orchestrator${path}`, {
    method, data, headers: { authorization: `Bearer ${token}` },
  });
  const text = await res.text();
  return { status: res.status(), body: text ? JSON.parse(text) : null };
}

/** The side pane: the shared-run panel's controls share names with the composer and plan pin. */
const pane = (page: Page) => page.locator(".ws-pane");
/** The run's state as the header words it (runsApi stateLabel). */
const runState = (page: Page) => page.locator(".ws-run-meta");
/** "Done, continue" is in the Terminal pane: open it, check, return to Advanced. */
async function doneButton(page: Page, check: (b: ReturnType<Page["getByRole"]>) => Promise<void>) {
  await page.getByRole("button", { name: "Terminal", exact: true }).click();
  await check(pane(page).getByRole("button", { name: "Done, continue" }));
  await page.getByRole("button", { name: "Advanced", exact: true }).click();
}
/** Stop from the composer; the Stop button itself is in the Terminal pane. */
async function stopRun(page: Page) {
  await page.locator("#ws-composer-input").fill("/stop");
  await page.locator("#ws-composer-input").press("Enter");
}

// Real services on a clean database seeded by deploy/pilot/stack.py; no API mocks.
test("P1 shared pilot: create → join → redirect → handoff → approve/apply → stop", async ({ browser }) => {
  const contexts = [await browser.newContext(), await browser.newContext()];
  const [leader, peer] = await Promise.all(contexts.map(c => c.newPage()));
  const faults: string[] = [];
  const otpLog = process.env.E2E_OTP_SIGNIN === "1" ? (process.env.E2E_IDENTITY_LOG ?? "") : "";
  const otpMode = otpLog !== "";
  if (process.env.E2E_OTP_SIGNIN === "1") expect(otpMode).toBe(true);
  const base = process.env.E2E_BASE_URL ?? "http://localhost:3107";
  let offlineWindow = false; // the only place network faults are expected
  // Two contexts share one IP and dev-mode StrictMode mounts effects twice, so the
  // identity ws-ticket mint (60/min per IP) can answer 429 during reload/reconnect
  // legs. The app retries with backoff and presence still converges (asserted below);
  // only that rate-limit artifact is exempt, never another ws-ticket failure.
  const isTicketUrl = (url: string) => {
    try { return new URL(url).pathname === "/api/v1/ws-ticket"; } catch { return false; }
  };
  const ticketRateLimited = (url: string, status: number) => status === 429 && isTicketUrl(url);
  for (const page of [leader, peer]) {
    page.on("pageerror", error => faults.push(error.message));
    // Resource-load errors are covered by the response listener, which names the URL (and exempts the expected OTP 403).
    page.on("console", m => {
      const text = m.text();
      const ticketCors = isTicketUrl(text.match(/https?:\/\/[^\s'"]+/)?.[0] ?? "") && text.includes("CORS policy");
      if (!offlineWindow && m.type() === "error" && !text.startsWith("Failed to load resource") && !ticketCors) faults.push(text);
    });
    page.on("response", r => {
      const path = new URL(r.url()).pathname;
      // With ownership enforced the first /auth/login is refused (403) and the form flips to the OTP step.
      if (r.status() >= 400 && !(otpMode && r.status() === 403 && path === "/api/v1/auth/login") && !ticketRateLimited(r.url(), r.status())) faults.push(`${r.status()} ${path}`);
    });
    page.on("requestfailed", r => {
      if (!offlineWindow && r.failure()?.errorText !== "net::ERR_ABORTED" && !(isTicketUrl(r.url()) && r.failure()?.errorText === "net::ERR_FAILED")) faults.push(`${new URL(r.url()).pathname}: ${r.failure()?.errorText}`);
    });
  }
  try {
    for (const [i, page] of [leader, peer].entries()) {
      await page.goto(`${base}/login`);
      await page.getByLabel("Email address").fill(`pilot-${i === 0 ? "a" : "b"}@harness.test`);
      const email = `pilot-${i === 0 ? "a" : "b"}@harness.test`;
      await page.getByRole("button", { name: "Enter the harness" }).click();
      if (otpMode) {
        const otp = page.getByPlaceholder("123456");
        await expect(otp).toBeVisible(); // bypass is off: the server demanded inbox proof
        await otp.fill(await readOtpFromLog(otpLog, email));
        await page.getByRole("button", { name: /Verify code/i }).click();
      }
      await expect(page.getByRole("heading", { name: "New run" })).toBeVisible();
    }
    // The composer proposes the plan and opens the run; the plan is approved from the pin.
    await leader.locator("#ws-composer-input").fill("P1_DELETE: withhold gone.txt until reviewed");
    await leader.locator("#ws-composer-input").press("Enter");
    await leader.waitForURL(/\/projects\/p1-project\/runs\//, { timeout: 60000 });
    await leader.getByRole("button", { name: "Approve plan", exact: true }).click();
    await expect(leader.getByTestId("plan-start")).toBeVisible();
    const href = new URL(leader.url()).pathname;
    expect(href).toMatch(/^\/projects\/p1-project\/runs\//);
    // The shared-run panel lives in the Advanced pane.
    for (const page of [leader, peer]) await page.goto(`${base}${href}?pane=advanced`);
    for (const page of [leader, peer]) await pane(page).getByRole("button", { name: "Join this run" }).click();
    await pane(leader).getByRole("button", { name: "Become session leader" }).click();
    await expect(pane(peer).getByTestId("leader-line")).toContainText("p1-a");
    await pane(peer).getByLabel("Direction for the agent").fill("Keep keep.txt unchanged");
    await pane(peer).getByRole("button", { name: "Send direction" }).click();
    // A non-holder's guidance is queued, not sent: the sender is told so and the leader accepts it first.
    await expect(pane(peer).getByTestId("direction-notice")).toContainText("queued");
    const suggestions = pane(leader).getByRole("region", { name: "Suggestions waiting" });
    await expect(suggestions).toContainText("Keep keep.txt unchanged");
    await suggestions.getByRole("button", { name: "Accept" }).click();
    await expect(pane(leader).getByRole("log", { name: "Collaboration history" })).toContainText("Keep keep.txt unchanged");
    await pane(leader).getByLabel("Hand off lead to").selectOption("p1-b");
    await pane(leader).getByRole("button", { name: "Offer handoff" }).click();
    await pane(peer).getByTestId("handoff-offer").getByRole("button", { name: "Accept", exact: true }).click();
    await expect(pane(leader).getByTestId("leader-line")).toContainText("p1-b");
    await peer.getByTestId("plan-start").click(); // Start lives on the plan pin
    await expect(pane(peer).getByRole("button", { name: "Approve this change" })).toBeVisible({ timeout: 45000 });
    await expect(pane(peer).getByLabel("Proposed change")).toContainText("-delete me only after approval");
    await doneButton(peer, (b) => expect(b).toBeDisabled());
    await pane(peer).getByRole("button", { name: "Approve this change" }).click();
    await doneButton(peer, (b) => expect(b).toBeDisabled());
    await pane(peer).getByRole("button", { name: "Apply approved change" }).click();
    await expect(pane(peer).getByTestId("shared-run-panel")).toContainText("Done");
    await doneButton(peer, (b) => expect(b).toBeEnabled());
    await stopRun(peer);
    // The header must refresh on its own (it used to stay stale after stop).
    // Plain-language labels (runsApi.ts): done/completed read "Finished", stopped "Stopped by a person".
    await expect(runState(peer)).toContainText(/finished|stopped/i, { timeout: 15000 });

    // ---- Session 2 legs, on a SECOND run so they can be checked against the first run's data ----
    const run1 = href.split("/").pop()!;
    const run1Panel = (page: Page) => pane(page).getByTestId("shared-run-panel");
    const history = (page: Page) => pane(page).getByRole("log", { name: "Collaboration history" });
    let run2 = "";
    let run2Href = "";
    await test.step("setup: second run (held open), both join, p1-a leads and starts it", async () => {
      const plan = await api(leader, "POST", "/plans", { goal: "P1_SLOW: keep the second run open", projectId: "p1-project" });
      expect(plan.status).toBe(201);
      const approved = await api(leader, "POST", `/plans/${plan.body.planId}/approve`, {});
      expect(approved.status).toBe(200);
      run2 = approved.body.runId;
      run2Href = `/projects/p1-project/runs/${run2}?pane=advanced`;
      expect(run2).not.toBe(run1);
      for (const page of [leader, peer]) {
        await page.goto(`${base}${run2Href}`);
        await pane(page).getByRole("button", { name: "Join this run" }).click();
      }
      await pane(leader).getByRole("button", { name: "Become session leader" }).click();
      await leader.getByTestId("plan-start").click(); // Start lives on the plan pin
      await expect(runState(leader)).toContainText(/working|executing/i, { timeout: 45000 });
      await expect(pane(peer).getByTestId("leader-line")).toContainText("p1-a");
    });

    await test.step("leg (b) cross-run isolation: run 2 shows none of run 1's data (and vice versa)", async () => {
      for (const page of [leader, peer]) {
        await expect(pane(page).getByTestId("leader-line")).toContainText("Led by p1-a");
        await expect(run1Panel(page).getByText("No high-impact requests.")).toBeVisible();
        await expect(history(page)).not.toContainText(/Keep keep\.txt|offered the lead|accepted the lead/);
        await expect(run1Panel(page)).not.toContainText("gone.txt");
        await expect(pane(page).getByTestId("goal-line")).toContainText("P1_SLOW: keep the second run open");
        await expect(pane(page).getByTestId("goal-line")).not.toContainText("P1_DELETE");
      }
      const run1Approvals = (await api(peer, "GET", `/runs/${run1}/approvals`)).body.approvals as { id: string; digest: string; paths: string[] }[];
      expect(run1Approvals.length).toBeGreaterThan(0);
      const run2Approvals = (await api(peer, "GET", `/runs/${run2}/approvals`)).body.approvals as { id: string }[];
      expect(run2Approvals).toEqual([]);
      // A run-1 approval id is not addressable through run 2's routes, even for run 2's leader.
      const cross = await api(leader, "POST", `/runs/${run2}/approvals/${run1Approvals[0].id}/decision`, { approve: true, digest: run1Approvals[0].digest });
      expect(cross.status).toBe(404);
      expect(JSON.stringify(run1Approvals)).toContain("gone.txt");
    });

    let approvalId = "";
    await test.step("leg (a) a changed proposal re-requires approval; the earlier approval does not carry over", async () => {
      const proposal = (diff: string) => ({ action: "modify", paths: ["docs/plan.md"], summary: "Update docs/plan.md intro", diff });
      const created = await api(peer, "POST", `/runs/${run2}/approvals`, proposal("-old intro\n+new intro v1"));
      expect(created.status).toBe(201);
      approvalId = created.body.id;
      const v1 = created.body.digest as string;
      const card = (page: Page) => pane(page).getByTestId(`approval-${approvalId}`);
      // Pending decision names the responsible person; the non-leader cannot decide.
      await expect(pane(leader).getByTestId(`responsible-${approvalId}`)).toContainText("Decision needed from p1-a (you)");
      await expect(pane(peer).getByTestId(`responsible-${approvalId}`)).toContainText("Decision needed from p1-a");
      await expect(pane(peer).getByTestId("blocked-banner")).toContainText("p1-a decides 1 pending request");
      await expect(card(peer).getByRole("button", { name: "Approve this change" })).toHaveCount(0);
      await expect(pane(leader).getByTestId("file-docs/plan.md")).toContainText("Waiting for p1-a");
      await expect(pane(leader).getByTestId(`digest-${approvalId}`)).toHaveText(v1.slice(0, 8));
      // Approve with the keyboard only: focus the button, press Enter; focus lands on the card, not <body>.
      const approve = card(leader).getByRole("button", { name: "Approve this change" });
      await approve.focus();
      await expect(approve).toBeFocused();
      await leader.keyboard.press("Enter");
      await expect(card(leader)).toContainText("Approved");
      await expect(card(leader)).toBeFocused();
      await expect(pane(leader).getByTestId("file-docs/plan.md")).toContainText("Approved");
      for (const page of [leader, peer]) {
        await expect(pane(page).getByTestId(`decision-${approvalId}`)).toContainText("p1-a approved changing docs/plan.md");
      }
      // The requester changes the proposal: approval is void and it waits for a fresh decision.
      const amended = await api(peer, "PUT", `/runs/${run2}/approvals/${approvalId}`, proposal("-old intro\n+new intro v2 (changed after approval)"));
      expect(amended.status).toBe(200);
      expect(amended.body.state).toBe("pending");
      const v2 = amended.body.digest as string;
      expect(v2).not.toBe(v1);
      await expect(card(leader)).toContainText("Waiting for p1-a");
      await expect(pane(leader).getByTestId(`reopened-${approvalId}`)).toContainText("The earlier approval no longer applies");
      await expect(pane(leader).getByTestId(`digest-${approvalId}`)).toHaveText(v2.slice(0, 8));
      await expect(pane(leader).getByLabel("Proposed change")).toContainText("new intro v2 (changed after approval)");
      await expect(pane(leader).getByTestId("file-docs/plan.md")).toContainText("Waiting for p1-a");
      await expect(pane(leader).getByTestId(`decision-${approvalId}`)).toHaveCount(0);
      await expect(card(leader).getByRole("button", { name: "Approve this change" })).toBeVisible();
      // A decision made on the version the approver reviewed earlier is refused by the server.
      const stale = await api(leader, "POST", `/runs/${run2}/approvals/${approvalId}/decision`, { approve: true, digest: v1 });
      expect(stale.status).toBe(409);
      expect(JSON.stringify(stale.body)).toContain("DIGEST_MISMATCH");
      await card(leader).getByRole("button", { name: "Approve this change" }).click();
      await expect(card(leader)).toContainText("Approved");
      await expect(card(peer)).toContainText("Approved");
      await expect(pane(peer).getByTestId(`digest-${approvalId}`)).toHaveText(v2.slice(0, 8));
    });

    await test.step("leg (b, reverse) run 1's page shows none of run 2's data", async () => {
      const other = await contexts[1].newPage();
      await other.goto(`${base}/projects/p1-project/runs/${run1}?pane=advanced`);
      await expect(pane(other).getByTestId("leader-line")).toContainText("Led by p1-b");
      await expect(run1Panel(other)).toContainText("gone.txt");
      await expect(pane(other).getByTestId("goal-line")).toContainText("P1_DELETE: withhold gone.txt until reviewed");
      await expect(run1Panel(other)).not.toContainText("docs/plan.md");
      await expect(history(other)).not.toContainText("P1_SLOW");
      await other.close();
    });

    await test.step("leg (c) refresh and reconnect survival, mid-run", async () => {
      await expect(runState(leader)).toContainText(/working|executing/i);
      const rows = (page: Page) => history(page).locator("li").allInnerTexts();
      await expect.poll(async () => (await rows(leader)).length).toBeGreaterThan(2);
      const before = await rows(leader);
      await Promise.all([leader.reload(), peer.reload()]);
      for (const page of [leader, peer]) {
        await expect(pane(page).getByTestId("leader-line")).toContainText("Led by p1-a");
        const roster = pane(page).getByRole("list", { name: "Participants" });
        await expect(roster).toContainText("p1-a");
        await expect(roster).toContainText("p1-b");
        await expect(runState(page)).toContainText(/working|executing/i);
        await expect(pane(page).getByTestId(`approval-${approvalId}`)).toContainText("Approved");
        await expect(pane(page).getByTestId(`decision-${approvalId}`)).toContainText("p1-a approved changing docs/plan.md");
        await expect.poll(() => rows(page)).toEqual(before);
      }
      // Network drop on the peer: it shows an error, the leader keeps working, and the peer catches up on its own.
      offlineWindow = true;
      await contexts[1].setOffline(true);
      // With the push socket up the UI's safety poll is 20 s, so the error can take that long to show.
      await expect(pane(peer).getByTestId("shared-run-panel").getByRole("alert")).toBeVisible({ timeout: 30000 });
      await pane(leader).getByLabel("Direction for the agent").fill("Sent while the peer was offline");
      await pane(leader).getByRole("button", { name: "Send direction" }).click();
      await expect(history(leader)).toContainText("Sent while the peer was offline");
      await contexts[1].setOffline(false);
      await expect(history(peer)).toContainText("Sent while the peer was offline", { timeout: 20000 });
      await expect(pane(peer).getByTestId("shared-run-panel").getByRole("alert")).toHaveCount(0);
      await expect(pane(peer).getByTestId("leader-line")).toContainText("Led by p1-a");
      offlineWindow = false;
      await stopRun(leader);
      await expect(runState(leader)).toContainText(/finished|stopped/i, { timeout: 15000 });
      await leader.screenshot({ path: "test-results/multiplayer-run2.png", fullPage: true });
    });
    // Both people are still on the run: the header shows who is here.
    await expect(leader.getByTestId("presence-avatars")).toBeVisible({ timeout: 30000 });
    expect(faults).toEqual([]);
    await peer.screenshot({ path: "test-results/multiplayer-complete.png", fullPage: true });
  } finally {
    for (const context of contexts) await context.close();
  }
});
