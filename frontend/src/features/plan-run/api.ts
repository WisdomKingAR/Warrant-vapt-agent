import { api } from "@/shared/api/client";
import type { Run } from "./types";

export const postRun = (scopeId: string, request: string, mode: string) =>
  api<Run>("/api/runs/", { method: "POST", body: JSON.stringify({ scopeId, request, mode }) });

export const getRun = (runId: string) => api<Run>(`/api/runs/${runId}`);

export const postStop = (runId: string) =>
  api<{ runId: string; stopReason: string }>(`/api/runs/${runId}/stop`, { method: "POST", body: JSON.stringify({ reason: "analystStopped" }) });

