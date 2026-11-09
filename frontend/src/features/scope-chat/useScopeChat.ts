"use client";
import { useState, useCallback } from "react";
import { postScope, checkTarget } from "./api";
import type { Scope, CheckResult } from "./types";
import { useScope } from "@/app/providers";

export function useScopeChat() {
  const { setScopeId } = useScope();
  const [scope, setScope] = useState<Scope | null>(null);
  const [checkResult, setCheckResult] = useState<CheckResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = useCallback(async (targets: string[], exclusions: string[], allowedTools: string[]) => {
    setLoading(true); setError(null);
    try {
      const s = await postScope({ targets, exclusions, allowedTools, assetImpact: {}, rateLimits: {} });
      setScope(s);
      setScopeId(s.scopeId);
    } catch (e) { setError(String(e)); }
    finally { setLoading(false); }
  }, []);

  const check = useCallback(async (target: string) => {
    if (!scope) return;
    setLoading(true); setError(null);
    try {
      const r = await checkTarget(scope.scopeId, target);
      setCheckResult(r);
    } catch (e) { setError(String(e)); }
    finally { setLoading(false); }
  }, [scope]);

  return { scope, checkResult, loading, error, submit, check };
}

