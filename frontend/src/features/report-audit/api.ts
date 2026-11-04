import { api } from "@/shared/api/client";
import type { AuditEntry, Report, IntegrationRow } from "./types";

interface AuditResponse { entries: AuditEntry[]; total: number; }
interface IntegrationResponse { integrations: IntegrationRow[]; }
interface VerifyResponse { valid: boolean; firstBrokenSeq?: number; }

export const getAudit = (runId?: string) => {
  const qs = runId ? `?runId=${encodeURIComponent(runId)}` : "";
  return api<AuditResponse>(`/api/audit/${qs}`);
};
export const verifyAudit = () => api<VerifyResponse>("/api/audit/verify");
export const postReport = (runId: string) => api<Report>(`/api/reports/runs/${runId}`, { method: "POST" });
export const getIntegrations = () => api<IntegrationResponse>("/api/integrations/");

