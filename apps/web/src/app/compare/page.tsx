"use client";

import { useEffect, useState } from "react";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Select,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { CompareChange, CompareResponse, DocumentSummary } from "@/lib/types";

function ChangeList({ title, items, tone }: { title: string; items: CompareChange[]; tone: "green" | "red" | "yellow" }) {
  return (
    <Card className="p-5">
      <h3 className="text-sm font-semibold">
        {title} <span className="text-zinc-400">({items.length})</span>
      </h3>
      <ul className="mt-3 space-y-2">
        {items.length === 0 && (
          <li className="text-xs text-zinc-400">None</li>
        )}
        {items.map((c, i) => (
          <li
            key={i}
            className="rounded-lg border border-zinc-200 bg-zinc-50 p-3 text-sm dark:border-zinc-700 dark:bg-zinc-800/60"
          >
            {c.location && (
              <span className="mb-1 block text-xs font-medium text-zinc-500 dark:text-zinc-400">
                {c.location}
              </span>
            )}
            {c.old_text && (
              <p className="text-xs text-red-600 line-through dark:text-red-400">{c.old_text}</p>
            )}
            {c.new_text && (
              <p className="text-xs text-emerald-700 dark:text-emerald-400">{c.new_text}</p>
            )}
            {!c.old_text && !c.new_text && c.detail && (
              <p className="text-xs text-zinc-600 dark:text-zinc-300">{c.detail}</p>
            )}
          </li>
        ))}
      </ul>
    </Card>
  );
}

export default function ComparePage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [docA, setDocA] = useState("");
  const [docB, setDocB] = useState("");
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    api
      .listDocuments({ status: "processed" })
      .then((r) => setDocs(r.items ?? []))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load documents"));
  }, [ready]);

  async function compare(e: React.FormEvent) {
    e.preventDefault();
    if (!docA || !docB || docA === docB) {
      setError("Pick two different documents to compare.");
      return;
    }
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      setResult(await api.compare(docA, docB));
    } catch (err) {
      if (err instanceof UnauthorizedError) throw err;
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setLoading(false);
    }
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <h2 className="text-2xl font-semibold">Compare documents</h2>

        <Card className="p-5">
          <form onSubmit={compare} className="flex flex-wrap items-center gap-3">
            <Select className="min-w-[200px] flex-1" value={docA} onChange={(e) => setDocA(e.target.value)}>
              <option value="">Document A…</option>
              {docs.map((d) => (
                <option key={d.id} value={d.id}>{d.title || d.filename}</option>
              ))}
            </Select>
            <span className="text-zinc-400">vs</span>
            <Select className="min-w-[200px] flex-1" value={docB} onChange={(e) => setDocB(e.target.value)}>
              <option value="">Document B…</option>
              {docs.map((d) => (
                <option key={d.id} value={d.id}>{d.title || d.filename}</option>
              ))}
            </Select>
            <Button type="submit" loading={loading} disabled={!docA || !docB}>
              Compare
            </Button>
          </form>
          {docs.length < 2 && (
            <p className="mt-3 text-xs text-zinc-400">
              You need at least two processed documents.
            </p>
          )}
        </Card>

        {loading && <PageSpinner />}
        {error && <ErrorState message={error} />}

        {result && (
          <div className="space-y-4">
            {result.summary && (
              <Card className="p-5">
                <h3 className="text-sm font-semibold">AI summary</h3>
                <p className="mt-2 text-sm leading-relaxed text-zinc-700 dark:text-zinc-300">
                  {result.summary}
                </p>
              </Card>
            )}
            <div className="grid gap-4 lg:grid-cols-3">
              <ChangeList title="Added" items={result.added ?? []} tone="green" />
              <ChangeList title="Removed" items={result.removed ?? []} tone="red" />
              <ChangeList title="Modified" items={result.modified ?? []} tone="yellow" />
            </div>
          </div>
        )}

        {!result && !loading && !error && (
          <EmptyState message="Select two documents to see a side-by-side diff." />
        )}
      </div>
    </AppShell>
  );
}
