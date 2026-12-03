import type { PresenceEntry } from "../../app/projects/[projectId]/runs/[runId]/controlApi";

/** Participants whose presence announcement says they are typing direction. */
export function typingParticipants(entries: readonly PresenceEntry[]): string[] {
  return entries
    .filter((e) => !e.self && /typing/i.test(e.announcement ?? ""))
    .map((e) => e.userId);
}