import { createContext, useContext, useEffect, useRef, useState, type ReactNode } from "react";
import { ApiError, apiFetch, isUserProfile, type ApiRequest, type UserProfile } from "./api";

type Session = { token: string; user: UserProfile };
type AuthContextValue = {
  user: UserProfile | null;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
  request: ApiRequest;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const sessionRef = useRef<Session | null>(null);
  const pending = useRef(new Set<AbortController>());

  function abortPending() {
    pending.current.forEach((controller) => controller.abort());
    pending.current.clear();
  }

  useEffect(() => () => abortPending(), []);

  function logout() {
    sessionRef.current = null;
    abortPending();
    setSession(null);
  }

  async function login(username: string, password: string) {
    const controller = new AbortController();
    pending.current.add(controller);
    try {
      const response = await apiFetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
        signal: controller.signal,
      });
      const payload: unknown = await response.json();
      if (typeof payload !== "object" || payload === null || !("access_token" in payload)
        || typeof payload.access_token !== "string") throw new Error("Invalid login response.");
      const token = payload.access_token;
      const profileResponse = await apiFetch("/auth/me", { signal: controller.signal }, token);
      const profile: unknown = await profileResponse.json();
      if (!isUserProfile(profile)) throw new Error("Invalid profile response.");
      if (controller.signal.aborted) return;
      const nextSession = { token, user: profile };
      sessionRef.current = nextSession;
      setSession(nextSession);
    } finally {
      pending.current.delete(controller);
    }
  }

  const request: ApiRequest = async (path, init = {}) => {
    const current = sessionRef.current;
    if (!current) throw new ApiError(401, "Your session is not valid.");
    const controller = new AbortController();
    const externalSignal = init.signal;
    const abort = () => controller.abort();
    if (externalSignal?.aborted) controller.abort();
    else externalSignal?.addEventListener("abort", abort, { once: true });
    pending.current.add(controller);
    try {
      return await apiFetch(path, { ...init, signal: controller.signal }, current.token);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401 && sessionRef.current === current) logout();
      throw error;
    } finally {
      externalSignal?.removeEventListener("abort", abort);
      pending.current.delete(controller);
    }
  };

  return <AuthContext.Provider value={{ user: session?.user ?? null, login, logout, request }}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);
  if (!context) throw new Error("AuthProvider is missing.");
  return context;
}