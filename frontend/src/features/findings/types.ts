export interface Finding {
  findingId: string; runId: string; title: string; severity: string;
  status: string; assetHost: string; assetPort?: number;
  firstSeen: string; rejectionReason?: string; observation?: string;
  aiInference?: Record<string, unknown>; evidence?: Evidence[];
}
export interface Evidence {
  evidenceId: string; tool: string; rawRef: string;
  excerpt: string; sha256: string; capturedAt: string;
}

