export interface AuditEntry { seq: number; timestamp: string; actor: string; event: string; entryHash: string; payloadHash: string; }
export interface Report { reportId?: string; runId: string; htmlPath?: string; pdfPath?: string | null; pdfError?: string | null; status: string; generatedAt?: string; }
export interface IntegrationRow { tool: string; status: string; mode: string; notes: string; }

