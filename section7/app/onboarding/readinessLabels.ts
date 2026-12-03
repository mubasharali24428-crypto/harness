/** Plain labels for orchestrator readiness component codes (E6 copy). */
export function readinessComponentLabel(code: string): string {
  const upper = code.trim().toUpperCase();
  if (upper.startsWith("ENGINE_")) return "Execution engine";
  if (upper.startsWith("PROVIDER_")) return "Model provider";
  if (upper === "WORKER" || upper === "WORKER-DAEMON") return "Run worker";
  if (upper === "SANDBOX") return "Sandbox";
  if (upper === "REPOSITORY" || upper === "REPO") return "Repository";
  if (upper === "ROLE") return "Your role";
  return code.replace(/_/g, " ").toLowerCase().replace(/^\w/, (c) => c.toUpperCase());
}