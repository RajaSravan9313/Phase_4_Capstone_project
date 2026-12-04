export type UserProfile = {
  id: number;
  username: string;
  role: "admin" | "viewer";
  is_active: boolean;
  created_at: string;
};

export class ApiError extends Error {
  constructor(public readonly status: number, message: string) {
    super(message);
  }
}

export type ApiRequest = (path: string, init?: RequestInit) => Promise<Response>;

export async function apiFetch(path: string, init: RequestInit = {}, token?: string): Promise<Response> {
  const url = new URL(path, window.location.origin);
  if (!path.startsWith("/") || path.startsWith("//") || url.origin !== window.location.origin) {
    throw new Error("Invalid API path.");
  }
  if (!(url.pathname === "/devices" || url.pathname.startsWith("/devices/")
    || url.pathname === "/alerts" || url.pathname === "/analytics/devices"
    || url.pathname === "/auth/login" || url.pathname === "/auth/me")) {
    throw new Error("Invalid API path.");
  }
  const headers = new Headers(init.headers);
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${url.pathname}${url.search}`, {
    ...init,
    headers,
    credentials: "omit",
    redirect: "error",
  });
  if (!response.ok) {
    const message = response.status === 401 ? "Your session is not valid."
      : response.status === 403 ? "You do not have permission for this action."
      : response.status === 422 ? "Please check the submitted information."
      : response.status === 409 ? "The device already exists."
      : "The server could not complete the request.";
    throw new ApiError(response.status, message);
  }
  return response;
}

export function isUserProfile(value: unknown): value is UserProfile {
  if (typeof value !== "object" || value === null) return false;
  const profile = value as Record<string, unknown>;
  return typeof profile.id === "number" && typeof profile.username === "string"
    && (profile.role === "admin" || profile.role === "viewer")
    && profile.is_active === true && typeof profile.created_at === "string";
}