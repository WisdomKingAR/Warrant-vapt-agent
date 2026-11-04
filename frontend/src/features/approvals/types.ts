export interface Approval {
  approvalId: string; runId: string; actionId: string;
  tool: string; target: string; profile: string;
  status: string; decidedAt?: string; reason?: string;
}

