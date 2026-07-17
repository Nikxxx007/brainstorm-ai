export class ApiError extends Error {
  status: number;
  code?: string;
  details?: unknown;

  constructor(message: string, status: number, code?: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

const DEFAULT_API_BASE_URL = "http://127.0.0.1:8000";

export function getApiBaseUrl() {
  return process.env.NEXT_PUBLIC_API_BASE_URL ?? DEFAULT_API_BASE_URL;
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.status === 204) {
    return undefined as T;
  }

  const text = await response.text();
  if (!text) {
    return undefined as T;
  }

  return JSON.parse(text) as T;
}

export async function apiClient<T>(path: string, options: RequestInit = {}): Promise<T> {
  const baseUrl = getApiBaseUrl().replace(/\/$/, "");
  let response: Response;

  try {
    response = await fetch(`${baseUrl}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers ?? {})
      }
    });
  } catch (error) {
    throw new ApiError(
      `Could not reach backend API at ${baseUrl}. Check that Uvicorn is running and NEXT_PUBLIC_API_BASE_URL is correct.`,
      0,
      "NETWORK_ERROR",
      error
    );
  }

  if (!response.ok) {
    const errorBody = await response.json().catch(() => null);
    const error = errorBody?.error ?? errorBody;
    throw new ApiError(
      error?.message ?? `API request failed with status ${response.status}`,
      response.status,
      error?.code,
      error?.details ?? errorBody
    );
  }

  return parseResponse<T>(response);
}

export const http = {
  get: <T>(path: string, options?: RequestInit) => apiClient<T>(path, { ...options, method: "GET" }),
  post: <T, B = unknown>(path: string, body?: B, options?: RequestInit) =>
    apiClient<T>(path, {
      ...options,
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body)
    }),
  patch: <T, B = unknown>(path: string, body?: B, options?: RequestInit) =>
    apiClient<T>(path, {
      ...options,
      method: "PATCH",
      body: body === undefined ? undefined : JSON.stringify(body)
    }),
  delete: <T>(path: string, options?: RequestInit) =>
    apiClient<T>(path, { ...options, method: "DELETE" })
};
