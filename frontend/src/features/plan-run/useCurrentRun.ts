"use client";
import { useCallback, useEffect, useState } from "react";
import { useRun } from "@/app/providers";
import { WarrantApiError, errorMessage } from "@/shared/api/client";
import { getActiveRun, getRun } from "./api";
import type { Run } from "./types";

/** Loads the current run and keeps refreshing it while it is working or paused. */
export function useCurrentRun() {
  const { runId, setRunId, restored } = useRun();
  const [loaded, setLoaded] = useState<Run | null>(null);
  const [error, setError] = useState<string | null>(null);
  const run = loaded && loaded.runId === runId ? loaded : null;
  const active = !run || run.status === "running" || run.status === "held";

  const refresh = useCallback(async () => {
    if (!runId) return;
    try {
      setLoaded(await getRun(runId));
      setError(null);
    } catch (e) {
      if (e instanceof WarrantApiError && e.status === 404) setRunId(null);
      else setError(`Could not refresh the run. ${errorMessage(e)}`);
    }
  }, [runId, setRunId]);

  // A scan started in another tab or session must still be reachable to stop or approve.
  useEffect(() => {
    if (!restored || runId) return;
    getActiveRun().then(r => { if (r.runId) setRunId(r.runId); }).catch(() => undefined);
  }, [restored, runId, setRunId]);

  useEffect(() => {
    if (!restored || !runId || !active) return;
    const first = window.setTimeout(() => void refresh(), 0);
    const timer = window.setInterval(() => void refresh(), 2500);
    return () => { window.clearTimeout(first); window.clearInterval(timer); };
  }, [restored, runId, active, refresh]);

  return { runId, setRunId, restored, run, error: runId ? error : null, refresh };
}
