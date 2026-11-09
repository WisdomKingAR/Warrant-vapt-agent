export interface Approval {
  approvalId: string; runId: string; actionId: string;
  tool: string; target: string; profile: string;
  decision: string | null; approver?: string | null;
  requestedAt: string; decidedAt?: string | null; reason?: string | null;
}

