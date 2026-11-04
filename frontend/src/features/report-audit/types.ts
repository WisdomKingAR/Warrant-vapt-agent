export interface AuditEntry { seq: number; timestamp: string; actor: string; event: string; hash: string; payload: string; }
export interface Report { reportId?: string; runId: string; htmlPath?: string; status: string; generatedAt?: string; }
export interface IntegrationRow { tool: string; status: string; mode: string; notes: string; }

