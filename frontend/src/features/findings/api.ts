import { api } from "@/shared/api/client";
import type { Finding, Evidence } from "./types";

interface FindingsResponse { findings: Finding[]; total: number; }

export const getFindings = (params?: { runId?: string; severity?: string }) => {
  const qs = new URLSearchParams();
  if (params?.runId) qs.set("runId", params.runId);
  if (params?.severity) qs.set("severity", params.severity);
  return api<FindingsResponse>(`/api/findings/?${qs}`);
};

export const getFinding = (id: string) => api<Finding>(`/api/findings/${id}`);
export const getEvidence = (id: string) => api<Evidence>(`/api/evidence/${id}`);

export const patchFinding = (id: string, field: string, value: string, reason: string) =>
  api<Finding>(`/api/findings/${id}`, { method: "PATCH", body: JSON.stringify({ field, value, reason }) });

export interface DebateResult {
  findingId: string;
  thesis: { claim: string; proposedSeverity: string; note: string; evidenceIds: string[] };
  antithesis: { verdict: string; note: string; checks: Record<string, boolean> };
  final: { status: string; uncertaintyNote: string };
  mode: "LIVE" | "REPLAY";
  sameModel?: boolean;
}

export const runDebate = (id: string) => api<DebateResult>(`/api/debate/${id}/run`, { method: "POST" });

export interface Explanation { explanation: string; fix: string; model: string; mode: "LIVE" | "REPLAY"; }

export const explainFinding = (id: string) => api<Explanation>(`/api/findings/${id}/explain`, { method: "POST" });
