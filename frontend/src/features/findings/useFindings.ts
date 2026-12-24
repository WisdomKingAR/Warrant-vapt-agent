"use client";
import { useEffect, useState } from "react";
import { errorMessage, WarrantApiError } from "@/shared/api/client";
import { getFindings } from "./api";
import type { Finding } from "./types";

interface Result { key: string; findings: Finding[]; error: string | null; disconnected: boolean; }

/** Polls findings. A null runId means all runs. Nothing loads while enabled is false. */
export function useFindings(enabled: boolean, runId: string | null, severity: string) {
  const [result, setResult] = useState<Result | null>(null);
  const key = `${runId ?? ""}|${severity}`;

  useEffect(() => {
    if (!enabled) return;
    let active = true;
    async function load() {
      try {
        const r = await getFindings({ runId: runId ?? undefined, severity: severity || undefined });
        if (active) setResult({ key, findings: r.findings, error: null, disconnected: false });
      } catch (e) {
        if (!active) return;
        const disconnected = e instanceof WarrantApiError && e.status === 0;
        setResult(prev => ({
          key,
          findings: prev?.key === key ? prev.findings : [],
          error: `Could not load findings. ${errorMessage(e)}`,
          disconnected,
        }));
      }
    }
    const first = setTimeout(() => void load(), 0);
    const timer = setInterval(() => void load(), 5000);
    return () => { active = false; clearTimeout(first); clearInterval(timer); };
  }, [enabled, runId, severity, key]);

  const current = result?.key === key ? result : null;
  return {
    findings: current?.findings ?? [],
    loading: current === null,
    error: current?.error ?? null,
    disconnected: current?.disconnected ?? false,
  };
}
