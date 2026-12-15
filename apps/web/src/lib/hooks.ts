"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuthStore } from "./auth";
import { useTheme } from "./theme";

/** Hydrates auth state, applies theme, and redirects to /login when unauthenticated. */
export function useRequireAuth() {
  const router = useRouter();
  const { token, hydrated, hydrate } = useAuthStore();
  useTheme();

  useEffect(() => {
    if (!hydrated) hydrate();
  }, [hydrated, hydrate]);

  useEffect(() => {
    if (hydrated && !token) router.replace("/login");
  }, [hydrated, token, router]);

  return { authed: !!token, ready: hydrated };
}

/** Redirects to the app shell when already authenticated (for /login). */
export function useRedirectIfAuthed() {
  const router = useRouter();
  const { token, hydrated, hydrate } = useAuthStore();
  useTheme();

  useEffect(() => {
    if (!hydrated) hydrate();
  }, [hydrated, hydrate]);

  useEffect(() => {
    if (hydrated && token) router.replace("/");
  }, [hydrated, token, router]);

  return { ready: hydrated && !token };
}
