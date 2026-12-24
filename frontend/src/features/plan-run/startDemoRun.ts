import { errorMessage } from "@/shared/api/client";
import { postRun, startRunLoop } from "./api";

const DEMO_REQUEST = "Review the demo web service for security issues.";
const failures = new Map<string, string>();

/** The loop request stays open until the run ends or pauses, so callers do not await it. */
export function launchLoop(runId: string): void {
  void startRunLoop(runId).catch(e => { failures.set(runId, errorMessage(e)); });
}

export const loopFailure = (runId: string) => failures.get(runId) ?? null;

export async function startDemoRun(scopeId: string): Promise<string> {
  const { runId } = await postRun(scopeId, DEMO_REQUEST, "REPLAY");
  launchLoop(runId);
  return runId;
}
