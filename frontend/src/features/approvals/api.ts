import { api } from "@/shared/api/client";
import type { Approval } from "./types";

interface ApprovalsResponse { approvals: Approval[]; }

export const getApprovals = () => api<ApprovalsResponse>("/api/approvals/");

export const postDecision = (approvalId: string, decision: "approve" | "reject", reason: string, token: string) =>
  api<Approval>(`/api/human/approvals/${approvalId}/decision`, {
    method: "POST",
    headers: { "X-Human-Token": token },
    body: JSON.stringify({ decision, reason }),
  });


/** Continues a held run. Stays open until the run ends or pauses again. */
export const postResume = (runId: string) =>
  api<{ runId: string; stopReason: string }>(`/api/runs/${runId}/resume`, { method: "POST" });
