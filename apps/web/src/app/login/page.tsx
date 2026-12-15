"use client";

import { useState } from "react";
import { api, UnauthorizedError } from "@/lib/api";
import { Button, Card, Input } from "@/components/ui";
import { useRedirectIfAuthed } from "@/lib/hooks";
import { useAuthStore } from "@/lib/auth";
import { PageSpinner } from "@/components/Spinner";

export default function LoginPage() {
  const { ready } = useRedirectIfAuthed();
  const setAuth = useAuthStore((s) => s.setAuth);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!ready) return <PageSpinner />;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res =
        mode === "login"
          ? await api.login({ email, password })
          : await api.register({ email, password, name: name || email });
      setAuth(res.access_token, res.user);
    } catch (err) {
      if (err instanceof UnauthorizedError) {
        setError("Invalid email or password");
      } else {
        setError(err instanceof Error ? err.message : "Authentication failed");
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm p-8">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-600 font-bold text-white">
            DM
          </div>
          <h1 className="text-xl font-semibold">DocuMind AI</h1>
          <p className="mt-1 text-sm text-zinc-500 dark:text-zinc-400">
            {mode === "login" ? "Sign in to your workspace" : "Create an account"}
          </p>
        </div>
        <form onSubmit={submit} className="space-y-4">
          {mode === "register" && (
            <Input
              placeholder="Name (optional)"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoComplete="name"
            />
          )}
          <Input
            type="email"
            required
            placeholder="Email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
          />
          <Input
            type="password"
            required
            minLength={8}
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
          />
          {error && (
            <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600 dark:bg-red-950/50 dark:text-red-300">
              {error}
            </p>
          )}
          <Button type="submit" className="w-full" loading={busy}>
            {mode === "login" ? "Sign in" : "Create account"}
          </Button>
        </form>
        <button
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setError(null);
          }}
          className="mt-4 w-full text-center text-sm text-indigo-600 hover:underline dark:text-indigo-400"
        >
          {mode === "login"
            ? "No account? Register"
            : "Already have an account? Sign in"}
        </button>
      </Card>
    </div>
  );
}
