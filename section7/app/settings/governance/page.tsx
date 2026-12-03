"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import AppShell from "@/components/AppShell";
import { BreadcrumbTrail } from "@/components/Breadcrumbs";
import { Button, Checkbox, Input, LoadingState, Notice, Select, Textarea } from "@/components/ui";
import { useHydrated } from "@/hooks/useHydrated";
import { getToken, loadSession } from "@/lib/auth";
import {
  OrganizationDto,
  OrganizationMemberDto,
  PolicyChangeRequestDto,
  PolicyDocumentDto,
  decideEmergencyGrant,
  getOrganizationHistory,
  getOrganization,
  getExecutionControl,
  getPolicyDecisions,
  inviteOrganizationMember,
  listEmergencyGrants,
  listOrganizationMembers,
  listOrganizations,
  listPolicyDocuments,
  listPolicyChangeRequests,
  previewPolicy,
  requestEmergencyGrant,
  requestStepupCode,
  setExecutionControl,
  savePolicyDocument,
  decidePolicyChange,
  patchOrganization,
  updateOrganizationMember,
  verifyStepupCode,
} from "./governanceApi";

const DEFAULT_POLICY: Record<string, unknown> = {
  rules: [],
  allow_lower_grants: false,
  stepup_actions: ["policy.save", "role.change", "export", "emergency.grant"],
  stepup_max_age_seconds: 300,
  emergency_max_minutes: 240,
};

const PERMISSIONS = ["read", "comment", "steer", "approve", "administer", "export", "billing"];

export default function GovernanceSettingsPage() {
  // Storage is read only after hydration so the first client render matches
  // the prerendered HTML (React #418).
  const hydrated = useHydrated();
  const session = hydrated ? loadSession() : null;
  const token = hydrated ? getToken() : null;
  const [organizations, setOrganizations] = useState<OrganizationDto[]>([]);
  const [orgId, setOrgId] = useState("");
  const selectedOrg = useMemo(() => organizations.find((org) => org.id === orgId) ?? null, [orgId, organizations]);
  const mayAdminister = selectedOrg?.role === "owner" || selectedOrg?.role === "admin";
  const [members, setMembers] = useState<OrganizationMemberDto[]>([]);
  const [policy, setPolicy] = useState<PolicyDocumentDto | null>(null);
  const [policyChanges, setPolicyChanges] = useState<PolicyChangeRequestDto[]>([]);
  const [policyText, setPolicyText] = useState("");
  const [previewChanges, setPreviewChanges] = useState<Array<Record<string, unknown>> | null>(null);
  const [targetUserId, setTargetUserId] = useState("");
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [decisions, setDecisions] = useState<Array<Record<string, unknown>>>([]);
  const [grants, setGrants] = useState<Array<Record<string, unknown>>>([]);
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("member");
  const [inviteToken, setInviteToken] = useState<string | null>(null);
  const [emergencyReason, setEmergencyReason] = useState("");
  const [stepupCode, setStepupCode] = useState("");
  const [executionReason, setExecutionReason] = useState("");
  const [eventRetentionDraft, setEventRetentionDraft] = useState("");
  const [auditRetentionDraft, setAuditRetentionDraft] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const refreshOrganizations = useCallback(async () => {
    if (!token) return;
    const response = await listOrganizations(token);
    setOrganizations(response.items);
    setOrgId((current) => current || response.items[0]?.id || "");
  }, [token]);

  useEffect(() => {
    refreshOrganizations().catch((cause: unknown) => setError(String((cause as Error)?.message ?? cause)));
  }, [refreshOrganizations]);

  const refreshOrg = useCallback(async () => {
    if (!token || !orgId || !mayAdminister) return;
    setLoading(true);
    setError(null);
    try {
      const [org, execution, roster, documents, orgHistory, policyDecisions, emergency, changes] = await Promise.all([
        getOrganization(orgId, token),
        getExecutionControl(orgId, token),
        listOrganizationMembers(orgId, token),
        listPolicyDocuments(orgId, token),
        getOrganizationHistory(orgId, token),
        getPolicyDecisions(orgId, token),
        listEmergencyGrants(orgId, token),
        listPolicyChangeRequests(orgId, token),
      ]);
      setOrganizations((current) => current.map((item) => item.id === org.id ? { ...item, ...org, executionDisabled: execution.disabled } : item));
      setMembers(roster.items);
      setTargetUserId((current) => current || roster.items[0]?.userId || "");
      setHistory(orgHistory.items);
      setDecisions(policyDecisions.decisions);
      setGrants(emergency.grants);
      setPolicyChanges(changes.requests);
      const document = documents.documents.find((item) => item.level === "org" && item.scopeId === orgId);
      const nextPolicy = document ?? { level: "org", scopeId: orgId, version: 0, doc: DEFAULT_POLICY };
      setPolicy(nextPolicy);
      setPolicyText(JSON.stringify(nextPolicy.doc, null, 2));
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    } finally {
      setLoading(false);
    }
  }, [mayAdminister, orgId, token]);

  useEffect(() => {
    setPolicy(null);
    setPreviewChanges(null);
    setTargetUserId("");
    refreshOrg();
  }, [refreshOrg]);

  useEffect(() => {
    setEventRetentionDraft(selectedOrg?.eventRetentionDays?.toString() ?? "");
    setAuditRetentionDraft(selectedOrg?.auditRetentionDays?.toString() ?? "");
  }, [orgId, selectedOrg?.eventRetentionDays, selectedOrg?.auditRetentionDays]);

  const onInvite = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token || !orgId) return;
    setError(null);
    setInviteToken(null);
    try {
      const result = await inviteOrganizationMember(orgId, inviteEmail.trim(), inviteRole, token);
      const raw = result.token;
      setInviteToken(typeof raw === "string" ? raw : null);
      setNotice("Invitation created. The token is shown once; send it only to the invited mailbox.");
      setInviteEmail("");
      await refreshOrg();
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onRole = async (member: OrganizationMemberDto, role: string) => {
    if (!token || !orgId) return;
    setError(null);
    try {
      await updateOrganizationMember(orgId, member.userId, role, token);
      await refreshOrg();
      setNotice(`Updated ${member.email} to ${role}.`);
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const parseDraft = (): PolicyDocumentDto | null => {
    if (!policy) return null;
    try {
      const doc = JSON.parse(policyText) as Record<string, unknown>;
      if (!doc || typeof doc !== "object" || Array.isArray(doc)) throw new Error("Policy must be a JSON object.");
      return { ...policy, doc };
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
      return null;
    }
  };

  const onPreview = async () => {
    if (!token || !orgId || !targetUserId) return;
    const draft = parseDraft();
    if (!draft) return;
    setError(null);
    setPreviewChanges(null);
    try {
      const result = await previewPolicy(orgId, draft, [targetUserId], token);
      setPreviewChanges(result.changes);
      setNotice(`Simulation complete: ${result.changes.length} permission result(s) change for the selected member.`);
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onSavePolicy = async () => {
    if (!token || !orgId || previewChanges === null) return;
    const draft = parseDraft();
    if (!draft) return;
    setError(null);
    try {
      const saved = await savePolicyDocument(orgId, draft, token);
      setPreviewChanges(null);
      setNotice(saved.pendingApproval
        ? "High-risk policy change submitted. A different organization admin must approve it."
        : "Policy saved with a version check and audit record.");
      await refreshOrg();
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onPolicyDecision = async (requestId: string, decision: "approve" | "reject") => {
    if (!token || !orgId) return;
    setError(null);
    try {
      await decidePolicyChange(orgId, requestId, decision, token);
      setNotice(`Policy change ${decision}d.`);
      await refreshOrg();
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onDualApprovalChange = async (enabled: boolean) => {
    if (!token || !orgId) return;
    setError(null);
    try {
      const updated = await patchOrganization(orgId, { requireDualApproval: enabled }, token);
      setOrganizations((current) => current.map((item) => item.id === orgId ? { ...item, ...updated } : item));
      setNotice(`Second-person approval ${enabled ? "required for high-risk policies" : "disabled"}.`);
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onSaveRetention = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token || !orgId) return;
    setError(null);
    try {
      const updated = await patchOrganization(orgId, {
        eventRetentionDays: eventRetentionDraft ? Number(eventRetentionDraft) : null,
        auditRetentionDays: auditRetentionDraft ? Number(auditRetentionDraft) : null,
      }, token);
      setOrganizations((current) => current.map((item) => item.id === orgId ? { ...item, ...updated } : item));
      setNotice("Organization retention windows saved. Blank values inherit deployment defaults.");
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onEmergencyRequest = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token || !orgId) return;
    setError(null);
    try {
      await requestEmergencyGrant(orgId, { permissions: ["steer"], reason: emergencyReason.trim(), durationMinutes: 30 }, token);
      setEmergencyReason("");
      setNotice("Emergency request recorded. A different eligible org admin must approve it.");
      await refreshOrg();
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onGrantDecision = async (grantId: string, decision: "approve" | "revoke") => {
    if (!token || !orgId) return;
    setError(null);
    try {
      await decideEmergencyGrant(orgId, grantId, decision, token);
      setNotice(`Emergency grant ${decision}d.`);
      await refreshOrg();
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onRequestStepup = async () => {
    if (!token || !session || !members.length) return;
    const email = members.find((member) => member.userId === session.principal.userId)?.email;
    if (!email) {
      setError("Your organization membership email is not available for re-authentication.");
      return;
    }
    setError(null);
    try {
      await requestStepupCode(email, token);
      setNotice(`Verification code sent to ${email}.`);
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onVerifyStepup = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token) return;
    setError(null);
    try {
      await verifyStepupCode(stepupCode.trim(), token);
      setStepupCode("");
      setNotice("This session is re-authenticated for high-impact organization changes.");
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  const onExecutionControl = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!token || !orgId || !selectedOrg) return;
    setError(null);
    try {
      const disabled = !selectedOrg.executionDisabled;
      const result = await setExecutionControl(orgId, disabled, executionReason.trim(), token);
      setOrganizations((current) => current.map((item) => item.id === orgId ? { ...item, executionDisabled: result.disabled } : item));
      setExecutionReason("");
      setNotice(disabled ? "Organization execution stopped. New and queued work is blocked; active runs stop as workers observe the change." : "Organization execution re-enabled.");
    } catch (cause) {
      setError(String((cause as Error)?.message ?? cause));
    }
  };

  return (
    <AppShell active="/settings">
      <BreadcrumbTrail items={[{ label: "Settings", href: "/settings" }, { label: "Organization governance" }]} />
      <h1>Organization governance</h1>
      {!hydrated && <LoadingState label="Loading your session" rows={2} />}
      {hydrated && !session && <p role="alert">Sign in to view organization governance.</p>}
      {error && <Notice tone="danger" role="alert">{error}</Notice>}
      {notice && <Notice tone="success" role="status">{notice}</Notice>}
      {organizations.length === 0 && session && <p>No organizations are linked to this account.</p>}
      {organizations.length > 0 && (
        <Select
          id="organization-select"
          label="Organization"
          className="mb-4 max-w-[520px]"
          value={orgId}
          onChange={(event) => setOrgId(event.target.value)}
          options={organizations.map((org) => ({ value: org.id, label: `${org.name} (${org.role})` }))}
        />
      )}
      {selectedOrg && !mayAdminister && (
        <p role="status">This organization role can view basic membership only. An owner or admin can manage governance.</p>
      )}
      {selectedOrg && mayAdminister && (
        <>
          <p>Organization role: <strong>{selectedOrg.role}</strong>. Admin changes are audited and version checked.</p>
          {loading && <p role="status">Loading organization controls…</p>}

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Emergency execution control</h2>
            <p role="status">Agent execution is {selectedOrg.executionDisabled ? "stopped" : "enabled"} for this organization.</p>
            <form onSubmit={onExecutionControl} style={{ display: "grid", gap: 8, maxWidth: 520 }}>
              <Input
                label="Reason"
                hint="At least 10 characters. It is recorded in the audit history."
                value={executionReason}
                minLength={10}
                maxLength={500}
                required
                onChange={(event) => setExecutionReason(event.target.value)}
              />
              <div>
                <Button type="submit" variant={selectedOrg.executionDisabled ? "secondary" : "danger"}>
                  {selectedOrg.executionDisabled ? "Re-enable execution" : "Stop organization execution"}
                </Button>
              </div>
            </form>
            <form onSubmit={onVerifyStepup} className="mt-3 flex max-w-[520px] flex-wrap items-end gap-3">
              <Button onClick={onRequestStepup}>Send verification code</Button>
              <Input
                label="Re-authentication code"
                className="w-48"
                value={stepupCode}
                maxLength={12}
                inputMode="numeric"
                onChange={(event) => setStepupCode(event.target.value)}
              />
              <Button
                type="submit"
                disabled={stepupCode.trim().length < 4}
                title={stepupCode.trim().length < 4 ? "Enter the code from the email first." : undefined}
              >
                Verify
              </Button>
            </form>
          </section>

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Organization data retention</h2>
            <p>Set shorter retention windows than the deployment defaults. Blank fields inherit the defaults.</p>
            <form onSubmit={onSaveRetention} style={{ display: "grid", gap: 8, maxWidth: 520 }}>
              <Input label="Agent event retention in days" type="number" min={1} max={3650} value={eventRetentionDraft} onChange={(event) => setEventRetentionDraft(event.target.value)} />
              <Input label="Audit history retention in days" type="number" min={1} max={3650} value={auditRetentionDraft} onChange={(event) => setAuditRetentionDraft(event.target.value)} />
              <div>
                <Button
                  type="submit"
                  disabled={selectedOrg.role !== "owner"}
                  title={selectedOrg.role !== "owner" ? "Only an organization owner can change this." : undefined}
                >
                  Save retention windows
                </Button>
              </div>
            </form>
            <p>Retention changes are audited. Data residency is fixed by the deployment region; this single-region pilot cannot move or guarantee tenant-specific regional placement.</p>
          </section>

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Membership</h2>
            <form onSubmit={onInvite} className="mb-3 flex flex-wrap items-end gap-3">
              <Input id="invite-email" label="Invite email" className="w-64" type="email" required value={inviteEmail} onChange={(event) => setInviteEmail(event.target.value)} />
              <Select
                id="invite-role"
                label="Organization role"
                className="w-44"
                value={inviteRole}
                onChange={(event) => setInviteRole(event.target.value)}
                options={[
                  { value: "admin", label: "Admin" },
                  { value: "billing_admin", label: "Billing admin" },
                  { value: "member", label: "Member" },
                  { value: "guest", label: "Guest" },
                ]}
              />
              <Button type="submit" variant="primary">Create invitation</Button>
            </form>
            {inviteToken && <p role="status">One-time invite token: <code>{inviteToken}</code></p>}
            <div className="table-scroll" tabIndex={0} role="region" aria-label="Organization members and roles">
              <table>
                <caption>Organization members and roles</caption>
                <thead><tr><th scope="col">Email</th><th scope="col">Role</th><th scope="col">Expires</th><th scope="col">Change role</th></tr></thead>
                <tbody>{members.map((member) => (
                  <tr key={member.userId}>
                    <td>{member.email}</td><td>{member.role}</td><td>{member.expiresAt ?? "—"}</td>
                    <td><label className="sr-only" htmlFor={`role-${member.userId}`}>Role for {member.email}</label>
                      <select id={`role-${member.userId}`} value={member.role} onChange={(event) => onRole(member, event.target.value)}>
                        <option value="owner">Owner</option><option value="admin">Admin</option>
                        <option value="billing_admin">Billing admin</option><option value="member">Member</option><option value="guest">Guest</option>
                      </select>
                    </td>
                  </tr>
                ))}</tbody>
              </table>
            </div>
          </section>

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Organization policy</h2>
            <p>Simulate a draft before saving. High-risk deny rules and lower-scope grants require a different admin's approval when dual approval is enabled.</p>
            <div className="grid gap-3">
              <Checkbox
                label="Require a second organization admin for high-risk policy changes"
                description={selectedOrg.role !== "owner" ? "Only an organization owner can change this." : undefined}
                checked={Boolean(selectedOrg.requireDualApproval)}
                disabled={selectedOrg.role !== "owner"}
                onChange={(event) => onDualApprovalChange(event.target.checked)}
              />
              <Select
                id="policy-target"
                label="Simulate for member"
                className="max-w-[520px]"
                value={targetUserId}
                onChange={(event) => { setTargetUserId(event.target.value); setPreviewChanges(null); }}
                options={members.map((member) => ({ value: member.userId, label: member.email }))}
              />
              <Textarea
                id="policy-json"
                label="Organization policy JSON"
                rows={14}
                spellCheck={false}
                value={policyText}
                onChange={(event) => { setPolicyText(event.target.value); setPreviewChanges(null); }}
                style={{ fontFamily: "var(--font-mono)" }}
              />
              <div className="flex flex-wrap gap-2">
                <Button onClick={onPreview} disabled={!targetUserId} title={!targetUserId ? "Choose a member to simulate for." : undefined}>
                  Simulate draft
                </Button>
                <Button
                  variant="primary"
                  onClick={onSavePolicy}
                  disabled={previewChanges === null}
                  title={previewChanges === null ? "Simulate the draft first; only a simulated policy can be saved." : undefined}
                >
                  Save simulated policy
                </Button>
              </div>
            </div>
            {previewChanges !== null && (
              <div role="status" aria-live="polite">
                <h3>Simulation results</h3>
                <p>{previewChanges.length} permission changes for {members.find((member) => member.userId === targetUserId)?.email ?? "the selected member"}.</p>
                <ul>{previewChanges.map((item, index) => (
                  <li key={`${String(item.permission)}-${index}`}>{String(item.permission)}: {JSON.stringify(item.current)} → {JSON.stringify(item.draft)}</li>
                ))}</ul>
              </div>
            )}
            {policyChanges.length > 0 && <div>
              <h3>Pending policy approvals</h3>
              {policyChanges.map((change) => <article key={change.id} style={{ borderTop: "1px solid var(--border, #ccc)", padding: 8 }}>
                <p>Requested by {members.find((member) => member.userId === change.requestedBy)?.email ?? change.requestedBy}; scope {change.level}:{change.scopeId}</p>
                <pre style={{ whiteSpace: "pre-wrap", maxHeight: 180, overflow: "auto" }}>{JSON.stringify(change.proposedDoc, null, 2)}</pre>
                <div className="flex gap-2">
                  <Button onClick={() => onPolicyDecision(change.id, "approve")}>Approve</Button>
                  <Button onClick={() => onPolicyDecision(change.id, "reject")}>Reject</Button>
                </div>
              </article>)}
            </div>}
          </section>

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Emergency access</h2>
            <form onSubmit={onEmergencyRequest} className="grid max-w-[520px] gap-3">
              <Textarea id="emergency-reason" label="Reason for a 30-minute agent steering grant" minLength={10} required value={emergencyReason} onChange={(event) => setEmergencyReason(event.target.value)} />
              <div>
                <Button type="submit">Request emergency access</Button>
              </div>
            </form>
            <ul>{grants.map((grant) => (
              <li key={String(grant.id)}>
                {String(grant.status)} — {String(grant.reason)}; expires {String(grant.expiresAt ?? "when approved")}{" "}
                {grant.status === "pending" && grant.requestedBy !== session?.principal.userId && <Button size="sm" onClick={() => onGrantDecision(String(grant.id), "approve")}>Approve</Button>}{" "}
                {(grant.status === "pending" || grant.status === "active") && <Button size="sm" variant="danger" onClick={() => onGrantDecision(String(grant.id), "revoke")}>Revoke</Button>}
              </li>
            ))}</ul>
          </section>

          <section className="card" style={{ maxWidth: 900, marginBottom: 16 }}>
            <h2>Administrative history</h2>
            <p><a href="/settings/billing">Billing controls</a> · <a href="/settings/team">Team membership</a></p>
            <h3>Organization changes</h3>
            <ul>{history.map((row) => <li key={String(row.seq)}>{String(row.action)} at {String(row.ts)}</li>)}</ul>
            <h3>Policy decisions</h3>
            <ul>{decisions.map((row) => <li key={String(row.id)}>{String(row.decision)} {String(row.permission)} on {String(row.resource)} — {String(row.reason)}</li>)}</ul>
          </section>
        </>
      )}
    </AppShell>
  );
}
