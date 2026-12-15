"use client";

import { create } from "zustand";

export const WORKSPACE_ID_KEY = "documind.workspace_id";
const TOKEN_KEY = "documind.token";
const USER_KEY = "documind.user";

export const DEFAULT_WORKSPACE_ID = "default";

function readToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

function readUser(): { id: string; email: string; name: string } | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

type AuthState = {
  token: string | null;
  user: { id: string; email: string; name: string } | null;
  hydrated: boolean;
  setAuth: (token: string, user: AuthState["user"]) => void;
  logout: () => void;
  hydrate: () => void;
  workspaceId: string;
};

export const useAuthStore = create<AuthState>((set) => ({
  token: null,
  user: null,
  hydrated: false,
  workspaceId: DEFAULT_WORKSPACE_ID,
  setAuth: (token, user) => {
    if (typeof window !== "undefined") {
      localStorage.setItem(TOKEN_KEY, token);
      if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
    }
    set({ token, user });
  },
  logout: () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(USER_KEY);
    }
    set({ token: null, user: null });
  },
  hydrate: () => {
    set({ token: readToken(), user: readUser(), hydrated: true });
  },
}));

export function getToken(): string | null {
  return useAuthStore.getState().token ?? readToken();
}

export function getWorkspaceId(): string {
  if (typeof window === "undefined") return DEFAULT_WORKSPACE_ID;
  return localStorage.getItem(WORKSPACE_ID_KEY) || DEFAULT_WORKSPACE_ID;
}

export function setWorkspaceId(id: string) {
  if (typeof window !== "undefined") {
    localStorage.setItem(WORKSPACE_ID_KEY, id);
  }
}
