import { api } from "@/shared/api/client";
import type { Run, ScopeSummary, Readiness } from "./types";

export const postRun = (scopeId: string, request: string, mode: string) =>
  api<{ runId: string; status: string; mode: string }>("/api/runs/", { method: "POST", body: JSON.stringify({ scopeId, request, mode }) });

export const startRunLoop = (runId: string) =>
  api<{ runId: string; stopReason: string }>(`/api/runs/${runId}/loop`, { method: "POST" });

export const getRun = (runId: string) => api<Run>(`/api/runs/${runId}`);

export const getScopeSummary = (scopeId: string) => api<ScopeSummary>(`/api/scope/${scopeId}`);

export const getReadiness = () => api<Readiness>("/api/integrations/readiness");

export const postStop = (runId: string) =>
  api<{ runId: string; stopReason: string }>(`/api/runs/${runId}/stop`, { method: "POST", body: JSON.stringify({ reason: "analystStopped" }) });

export interface ImportResult {
  runId: string;
  mode: "IMPORT";
  imported: string[];
  rejected: { host: string; reason: string }[];
  total: number;
}

export const postImport = (scopeId: string, format: string, file: File) => {
  const body = new FormData();
  body.set("scopeId", scopeId);
  body.set("file", file);
  return api<ImportResult>(`/api/import/${format}`, { method: "POST", body });
};

export const postResume = (runId: string) =>
  api<{ runId: string; stopReason: string }>(`/api/runs/${runId}/resume`, { method: "POST" });
