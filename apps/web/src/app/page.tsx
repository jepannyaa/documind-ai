"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { api, UnauthorizedError } from "@/lib/api";
import { AppShell, Card, Badge, Button, ErrorState } from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { WorkspaceStats } from "@/lib/types";

function formatBytes(bytes: number | undefined): string {
  if (!bytes || bytes <= 0) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / 1024 ** i).toFixed(1)} ${units[i]}`;
}

function StatCard({
  label,
  value,
  tone,
}: {
  label: string;
  value: string | number;
  tone?: "green" | "yellow" | "red" | "indigo";
}) {
  const tones = {
    green: "text-emerald-600 dark:text-emerald-400",
    yellow: "text-amber-600 dark:text-amber-400",
    red: "text-red-600 dark:text-red-400",
    indigo: "text-indigo-600 dark:text-indigo-400",
  };
  return (
    <Card className="p-5">
      <div className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
        {label}
      </div>
      <div className={`mt-2 text-3xl font-semibold ${tone ? tones[tone] : ""}`}>
        {value}
      </div>
    </Card>
  );
}

export default function DashboardPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [stats, setStats] = useState<WorkspaceStats | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.stats();
      setStats(data);
    } catch (e) {
      if (e instanceof UnauthorizedError) throw e;
      setError(
        e instanceof Error && e.message === "Backend unreachable"
          ? "Backend unreachable — start the API server and retry."
          : e instanceof Error
            ? e.message
            : "Failed to load stats"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl space-y-6">
        <h2 className="text-2xl font-semibold">Dashboard</h2>

        {loading && <PageSpinner />}

        {!loading && error && (
          <div className="space-y-4">
            <ErrorState message={error} onRetry={load} />
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              Check that the backend is running at{" "}
              <code className="rounded bg-zinc-100 px-1 dark:bg-zinc-800">
                {process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}
              </code>
              .
            </p>
          </div>
        )}

        {!loading && stats && (
          <>
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
              <StatCard label="Total documents" value={stats.total_documents} tone="indigo" />
              <StatCard label="Processed" value={stats.processed} tone="green" />
              <StatCard label="Processing" value={stats.processing} tone="yellow" />
              <StatCard label="Failed" value={stats.failed} tone="red" />
            </div>

            <div className="grid gap-4 lg:grid-cols-3">
              <Card className="p-5">
                <div className="text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                  Storage used
                </div>
                <div className="mt-2 text-2xl font-semibold">
                  {formatBytes(stats.storage_bytes)}
                </div>
              </Card>
              <div className="lg:col-span-2">
                <Card className="p-5">
                  <div className="flex items-center justify-between">
                    <h3 className="text-sm font-semibold">Recent uploads</h3>
                    <Link href="/documents">
                      <Button variant="secondary" size="sm">View all</Button>
                    </Link>
                  </div>
                  <div className="mt-3 divide-y divide-zinc-100 dark:divide-zinc-800">
                    {(stats.recent_uploads ?? []).length === 0 && (
                      <p className="py-4 text-sm text-zinc-500 dark:text-zinc-400">
                        No documents uploaded yet.{" "}
                        <Link href="/documents" className="text-indigo-600 hover:underline">
                          Upload one
                        </Link>
                        .
                      </p>
                    )}
                    {(stats.recent_uploads ?? []).map((d) => (
                      <Link
                        key={d.id}
                        href={`/documents/${d.id}`}
                        className="flex items-center justify-between py-2 text-sm hover:underline"
                      >
                        <span className="truncate">{d.title || d.filename}</span>
                        <span className="flex items-center gap-2 text-xs text-zinc-400">
                          {new Date(d.created_at).toLocaleDateString()}
                          <Badge
                            tone={
                              d.status === "processed"
                                ? "green"
                                : d.status === "failed"
                                  ? "red"
                                  : "yellow"
                            }
                          >
                            {d.status}
                          </Badge>
                        </span>
                      </Link>
                    ))}
                  </div>
                </Card>
              </div>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
