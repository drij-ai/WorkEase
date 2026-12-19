import { getAuthToken, clearAuthToken } from "../storage/secureToken";

// Render backend no live URL
export const API_BASE_URL = "https://workease-2p6c.onrender.com/api";

// Render free tier sleep mathi wake thay tyare timeout na aave te mate 45 seconds
const REQUEST_TIMEOUT_MS = 45000;

export class ApiError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const token = await getAuthToken();
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...(options.headers as Record<string, string>),
    };

    if (token) {
      headers.Authorization = `Token ${token}`;
    }

    const cleanEndpoint = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
    const cleanBase = API_BASE_URL.replace(/\/+$/, "");

    const response = await fetch(`${cleanBase}${cleanEndpoint}`, {
      ...options,
      headers,
      signal: controller.signal,
    });

    const data = await response.json().catch(() => ({}));

    if (response.status === 401) {
      await clearAuthToken();
      throw new ApiError(
        data.detail || "Session expired. Please log in again.",
        401,
        "UNAUTHORIZED"
      );
    }

    if (!response.ok) {
      const serverMsg =
        data.detail ||
        data.message ||
        data.error ||
        (Array.isArray(data.non_field_errors) ? data.non_field_errors[0] : null) ||
        "Request failed.";
      throw new ApiError(`${serverMsg} (HTTP ${response.status})`, response.status, data.code);
    }

    return data as T;
  } catch (err: any) {
    if (err?.name === "AbortError") {
      throw new ApiError("Connection timed out. Please try again.", 408, "TIMEOUT");
    }
    if (err instanceof ApiError) throw err;
    throw new ApiError("Network error. Check your internet connection.", 0, "NETWORK_ERROR");
  } finally {
    clearTimeout(timer);
  }
}
