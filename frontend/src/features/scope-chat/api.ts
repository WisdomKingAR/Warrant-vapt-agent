import { api } from "@/shared/api/client";
import type { Scope, CheckResult, LocalApp } from "./types";

interface ScopePayload {
  targets: string[];
  exclusions: string[];
  allowedTools: string[];
  assetImpact: Record<string, unknown>;
  rateLimits: Record<string, unknown>;
}

export const getTargets = () => api<LocalApp[]>("/api/targets");

export const postScope = (data: ScopePayload) =>
  api<Scope>("/api/scope/", { method: "POST", body: JSON.stringify(data) });

export const getScope = (id: string) => api<Scope>(`/api/scope/${id}`);

export const getRunMode = (runId: string) =>
  api<{ runId: string; mode: string }>(`/api/runs/${runId}`);

export const checkTarget = (scopeId: string, target: string) =>
  api<CheckResult>("/api/scope/check", {
    method: "POST",
    body: JSON.stringify({ scopeId, target }),
  });

export const suggestScan = (sentence: string) =>
  api<{ targets: string[]; tools: string[]; model: string }>("/api/assist/target", {
    method: "POST",
    body: JSON.stringify({ sentence }),
  });
