"use client";

import { useEffect, useState, useCallback } from "react";
import { api, API_BASE_URL, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Badge,
  Button,
  Card,
  ErrorState,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import { getWorkspaceId } from "@/lib/auth";
import type { HealthResponse } from "@/lib/types";

export default function SettingsPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setHealth(await api.health());
    } catch (e) {
      if (e instanceof UnauthorizedError) throw e;
      setError(
        e instanceof Error && e.message === "Backend unreachable"
          ? "Backend unreachable — the API is not responding."
          : e instanceof Error
            ? e.message
            : "Failed to load health"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!ready) return;
    load();
  }, [ready, load]);

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <h2 className="text-2xl font-semibold">Settings</h2>

        <Card className="p-5">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">Backend health</h3>
            <Button size="sm" variant="secondary" onClick={load}>Refresh</Button>
          </div>
          <div className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between">
              <span className="text-zinc-500 dark:text-zinc-400">API URL</span>
              <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-800">
                {API_BASE_URL}
              </code>
            </div>
            <div className="flex justify-between">
              <span className="text-zinc-500 dark:text-zinc-400">Workspace ID</span>
              <code className="rounded bg-zinc-100 px-1.5 py-0.5 text-xs dark:bg-zinc-800">
                {getWorkspaceId()}
              </code>
            </div>
            <div className="flex justify-between">
              <span className="text-zinc-500 dark:text-zinc-400">Status</span>
              {loading ? (
                <PageSpinner />
              ) : health ? (
                <Badge tone={health.status === "ok" ? "green" : "yellow"}>
                  {health.status}
                  {health.version ? ` · v${health.version}` : ""}
                </Badge>
              ) : (
                <Badge tone="red">unreachable</Badge>
              )}
            </div>
            {health?.providers?.llm && (
              <div className="flex justify-between">
                <span className="text-zinc-500 dark:text-zinc-400">LLM provider</span>
                <Badge tone={health.providers.llm.configured ? "green" : "gray"}>
                  {health.providers.llm.provider}
                  {health.providers.llm.model ? ` (${health.providers.llm.model})` : ""}
                  {health.providers.llm.configured ? " · configured" : " · not configured"}
                </Badge>
              </div>
            )}
            {health?.providers?.embedding && (
              <div className="flex justify-between">
                <span className="text-zinc-500 dark:text-zinc-400">Embedding provider</span>
                <Badge tone={health.providers.embedding.configured ? "green" : "gray"}>
                  {health.providers.embedding.provider}
                  {health.providers.embedding.model
                    ? ` (${health.providers.embedding.model})`
                    : ""}
                </Badge>
              </div>
            )}
          </div>
          {error && (
            <div className="mt-4">
              <ErrorState message={error} onRetry={load} />
            </div>
          )}
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-semibold">Appearance</h3>
          <p className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">
            Toggle light/dark with the sun icon in the top bar. Your choice is
            saved in localStorage.
          </p>
        </Card>
      </div>
    </AppShell>
  );
}
