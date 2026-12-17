"use client";
import { useState, useCallback, useEffect } from "react";
import { postScope, getScope, checkTarget } from "./api";
import type { Scope, CheckResult } from "./types";
import { useScope } from "@/app/providers";
import { errorMessage } from "@/shared/api/client";

export function useScopeChat() {
  const { scopeId, setScopeId, setRunId, restored } = useScope();
  const [scope, setScope] = useState<Scope | null>(null);
  const [checkResult, setCheckResult] = useState<CheckResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Coming back to this page: load the scope that was registered earlier.
  useEffect(() => {
    if (!restored || !scopeId || scope) return;
    let cancelled = false;
    getScope(scopeId)
      .then(s => { if (!cancelled) setScope(s); })
      .catch(() => { if (!cancelled) setScopeId(""); }); // id from a database that was reset
    return () => { cancelled = true; };
  }, [restored, scopeId, scope, setScopeId]);

  const submit = useCallback(async (targets: string[], exclusions: string[], allowedTools: string[]) => {
    setLoading(true); setError(null);
    try {
      const s = await postScope({ targets, exclusions, allowedTools, assetImpact: {}, rateLimits: {} });
      setScope(s);
      setCheckResult(null);
      setRunId(null); // an earlier run belongs to the replaced target
      setScopeId(s.scopeId);
      return true;
    } catch (e) { setError(errorMessage(e)); return false; }
    finally { setLoading(false); }
  }, [setScopeId, setRunId]);

  const check = useCallback(async (target: string) => {
    if (!scope) return;
    setLoading(true); setError(null);
    try {
      const r = await checkTarget(scope.scopeId, target);
      setCheckResult(r);
    } catch (e) { setError(errorMessage(e)); }
    finally { setLoading(false); }
  }, [scope]);

  const restoring = !restored || (scopeId !== "" && !scope);

  return { scope, restoring, checkResult, loading, error, submit, check };
}
