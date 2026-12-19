import { getAuthToken, clearAuthToken } from "../storage/secureToken";

// Tamara Render backend no real URL mukvo
// Jo tamara Django routes /api/ vagar na hoy (e.g. /auth/login/), to "/api" kadhi ne "https://workease-2p6c.onrender.com" rakhjo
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
      // Jo backend DRF TokenAuth use kare to `Bearer ` badli ne `Token ` kari devu
      headers.Authorization = `Bearer ${token}`;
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
      throw new ApiError("Session expired. Please log in again.", 401, "UNAUTHORIZED");
    }

    if (!response.ok) {
      throw new ApiError(
        data.detail || data.message || "Request failed.",
        response.status,
        data.code
      );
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
