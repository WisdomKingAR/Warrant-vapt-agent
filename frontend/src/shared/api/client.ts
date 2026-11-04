// Warrant shared API client — docs/06-finding-schema-and-api.md
// All HTTP calls go through this module. No API routes or server actions.

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface ApiError {
  error: string;
  message: string;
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

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { headers, ...rest } = options;
  const hasBody = rest.body !== undefined && rest.body !== null;
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      ...rest,
      headers: {
        ...(hasBody ? { "Content-Type": "application/json" } : {}),
        ...((headers as Record<string, string>) ?? {}),
      },
    });
  } catch {
    throw new WarrantApiError(`Cannot reach the backend at ${BASE_URL}. Is it running?`, 0);
  }
  // keep the rest of the function (the !res.ok block and the return) unchanged

  if (!res.ok) {
    const requestId = res.headers.get("x-request-id") ?? undefined;
    let errorMessage = `HTTP ${res.status}`;
    try {
      const body = (await res.json()) as Partial<ApiError>;
      errorMessage = body.message ?? body.error ?? errorMessage;
    } catch {
      // body not JSON — use status text
      errorMessage = res.statusText || errorMessage;
    }
    throw new WarrantApiError(errorMessage, res.status, requestId);
  }

  return res.json() as Promise<T>;
}
