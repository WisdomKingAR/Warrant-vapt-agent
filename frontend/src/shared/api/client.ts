// Warrant shared API client — docs/06-finding-schema-and-api.md
// All HTTP calls go through this module. No API routes or server actions.

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface ApiError {
  error?: string | { code?: string; message?: string; requestId?: string };
  message?: string;
  requestId?: string;
}

export class WarrantApiError extends Error {
  public readonly status: number;
  public readonly requestId: string | undefined;

  constructor(message: string, status: number, requestId?: string) {
    super(message);
    this.name = "WarrantApiError";
    this.status = status;
    this.requestId = requestId;
  }
}

/** A readable message for any thrown value, without the "WarrantApiError:" prefix. */
export function errorMessage(e: unknown): string {
  return e instanceof Error ? e.message : String(e);
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { headers, ...rest } = options;
  const hasBody = rest.body !== undefined && rest.body !== null;
  const isFormData = typeof FormData !== "undefined" && rest.body instanceof FormData;
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...rest,
      headers: {
        ...(hasBody && !isFormData ? { "Content-Type": "application/json" } : {}),
        ...((headers as Record<string, string>) ?? {}),
      },
    });
  } catch {
    throw new WarrantApiError(`Cannot reach the backend at ${BASE_URL}. Is it running?`, 0);
  }
  if (!res.ok) {
    let requestId = res.headers.get("x-request-id") ?? undefined;
    let errorMessage = `HTTP ${res.status}`;
    try {
      const body = (await res.json()) as ApiError;
      const detail = typeof body.error === "object" ? body.error : undefined;
      errorMessage = detail?.message ?? body.message ?? detail?.code ??
        (typeof body.error === "string" ? body.error : undefined) ?? errorMessage;
      requestId = detail?.requestId ?? body.requestId ?? requestId;
    } catch {
      // body not JSON — use status text
      errorMessage = res.statusText || errorMessage;
    }
    throw new WarrantApiError(
      requestId ? `${errorMessage} (request ${requestId})` : errorMessage,
      res.status,
      requestId,
    );
  }

  return res.json() as Promise<T>;
}


