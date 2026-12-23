"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useRun, useScope } from "@/app/providers";
import { startDemoRun } from "@/features/plan-run";
import { errorMessage } from "@/shared/api/client";
import { postScope } from "./api";

const DEMO_SCOPE = {
  targets: ["http://192.168.1.1:8080"],
  exclusions: [],
  allowedTools: ["nmap", "zap"],
  assetImpact: {},
  rateLimits: {},
};

export function useStartDemo() {
  const router = useRouter();
  const { setScopeId, restored } = useScope();
  const { setRunId } = useRun();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function start() {
    setLoading(true); setError(null);
    try {
      const { scopeId } = await postScope(DEMO_SCOPE);
      setRunId(null); // the backend refused above if a scan was still active
      setScopeId(scopeId);
      setRunId(await startDemoRun(scopeId));
      router.push("/run"); // stay in the loading state until the page changes
    } catch (e) {
      setError(errorMessage(e));
      setLoading(false);
    }
  }

  // Starting before saved values are read back would let them overwrite the demo.
  return { start, loading, error, ready: restored };
}
