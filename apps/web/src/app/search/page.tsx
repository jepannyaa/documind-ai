"use client";

import { useState } from "react";
import Link from "next/link";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Input,
  Select,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { SearchHit, SearchMode, SearchResponse } from "@/lib/types";

export default function SearchPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);

  async function run(e: React.FormEvent) {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setSearched(true);
    try {
      setResult(await api.search(query.trim(), mode));
    } catch (err) {
      if (err instanceof UnauthorizedError) throw err;
      setError(err instanceof Error ? err.message : "Search failed");
    } finally {
      setLoading(false);
    }
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-4xl space-y-6">
        <h2 className="text-2xl font-semibold">Search</h2>

        <Card className="p-5">
          <form onSubmit={run} className="flex flex-wrap gap-2">
            <Input
              placeholder="Search your documents…"
              className="min-w-[240px] flex-1"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
            <Select
              className="w-[170px]"
              value={mode}
              onChange={(e) => setMode(e.target.value as SearchMode)}
            >
              <option value="semantic">Semantic</option>
              <option value="keyword">Keyword</option>
              <option value="hybrid">Hybrid</option>
            </Select>
            <Button type="submit" loading={loading} disabled={!query.trim()}>
              Search
            </Button>
          </form>
        </Card>

        {loading && <PageSpinner />}

        {!loading && error && <ErrorState message={error} />}

        {!loading && !error && searched && result && (
          <>
            <p className="text-sm text-zinc-500 dark:text-zinc-400">
              {result.results.length} result(s) for “{result.query}” ·{" "}
              <Badge tone="indigo">{result.mode}</Badge>
            </p>
            {result.results.length === 0 ? (
              <EmptyState message="No results found." />
            ) : (
              <div className="space-y-3">
                {result.results.map((hit: SearchHit, i) => (
                  <Card key={i} className="p-4">
                    <div className="flex items-center justify-between gap-2">
                      <Link
                        href={`/documents/${hit.document_id}${hit.page ? `?page=${hit.page}` : ""}`}
                        className="truncate text-sm font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                      >
                        {hit.document_name || hit.document_id}
                        {hit.page !== undefined && ` (p.${hit.page})`}
                      </Link>
                      <Badge tone="gray">{hit.score.toFixed(3)}</Badge>
                    </div>
                    <p className="mt-2 text-sm leading-relaxed text-zinc-600 dark:text-zinc-300">
                      {hit.excerpt}
                    </p>
                  </Card>
                ))}
              </div>
            )}
          </>
        )}

        {!searched && (
          <EmptyState message="Enter a query to search across your document library." />
        )}
      </div>
    </AppShell>
  );
}
