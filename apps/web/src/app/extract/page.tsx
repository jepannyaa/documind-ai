"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Select,
  Textarea,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { DocumentSummary, ExtractResponse } from "@/lib/types";

const DEFAULT_SCHEMA = JSON.stringify(
  {
    fields: [
      { name: "parties", description: "Contract parties" },
      { name: "effective_date", type: "date" },
      { name: "total_value", type: "number" },
    ],
  },
  null,
  2
);

export default function ExtractPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [docId, setDocId] = useState("");
  const [schemaText, setSchemaText] = useState(DEFAULT_SCHEMA);
  const [result, setResult] = useState<ExtractResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!ready) return;
    api
      .listDocuments({ status: "processed" })
      .then((r) => setDocs(r.items ?? []))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load documents"));
  }, [ready]);

  async function run(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    let schema: unknown;
    try {
      schema = JSON.parse(schemaText);
    } catch {
      setError("Schema is not valid JSON. Fix it and retry.");
      return;
    }
    setLoading(true);
    setResult(null);
    try {
      setResult(await api.extract(docId, schema));
    } catch (err) {
      if (err instanceof UnauthorizedError) throw err;
      setError(err instanceof Error ? err.message : "Extraction failed");
    } finally {
      setLoading(false);
    }
  }

  function exportCsv() {
    if (!result) return;
    const rows = [
      ["field", "value", "page", "snippet"],
      ...result.fields.map((f) => [
        f.name,
        f.value === null || f.value === undefined ? "" : String(f.value),
        f.source?.page !== undefined ? String(f.source.page) : "",
        f.source?.snippet ?? "",
      ]),
    ];
    const csv = rows
      .map((r) => r.map((c) => `"${c.replace(/"/g, '""')}"`).join(","))
      .join("\n");
    const url = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    const a = document.createElement("a");
    a.href = url;
    a.download = "extraction.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  function exportJson() {
    if (!result) return;
    const url = URL.createObjectURL(
      new Blob([JSON.stringify(result, null, 2)], { type: "application/json" })
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "extraction.json";
    a.click();
    URL.revokeObjectURL(url);
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <h2 className="text-2xl font-semibold">Field extraction</h2>

        <Card className="p-5">
          <form onSubmit={run} className="space-y-4">
            <Select value={docId} onChange={(e) => setDocId(e.target.value)}>
              <option value="">Pick a processed document…</option>
              {docs.map((d) => (
                <option key={d.id} value={d.id}>{d.title || d.filename}</option>
              ))}
            </Select>
            <div>
              <label className="mb-1 block text-xs font-medium uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
                JSON field schema
              </label>
              <Textarea
                rows={8}
                className="font-mono text-xs"
                value={schemaText}
                onChange={(e) => setSchemaText(e.target.value)}
                spellCheck={false}
              />
            </div>
            {error && <ErrorState message={error} />}
            <Button type="submit" loading={loading} disabled={!docId}>
              Extract fields
            </Button>
          </form>
        </Card>

        {loading && <PageSpinner />}

        {result && (
          <Card className="overflow-x-auto">
            <div className="flex items-center justify-between border-b border-zinc-200 px-4 py-3 dark:border-zinc-800">
              <h3 className="text-sm font-semibold">
                Results ({result.fields.length} fields)
              </h3>
              <div className="flex gap-2">
                <Button size="sm" variant="secondary" onClick={exportCsv}>Export CSV</Button>
                <Button size="sm" variant="secondary" onClick={exportJson}>Export JSON</Button>
              </div>
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-zinc-200 text-left text-xs uppercase tracking-wide text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                  <th className="px-4 py-3">Field</th>
                  <th className="px-4 py-3">Value</th>
                  <th className="px-4 py-3">Source</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {result.fields.map((f, i) => (
                  <tr key={i}>
                    <td className="px-4 py-3 font-medium">{f.name}</td>
                    <td className="px-4 py-3">
                      {f.value === null || f.value === undefined ? (
                        <span className="text-zinc-400">null</span>
                      ) : (
                        String(f.value)
                      )}
                    </td>
                    <td className="px-4 py-3 text-xs text-zinc-500 dark:text-zinc-400">
                      {f.source ? (
                        <span>
                          {f.source.page !== undefined && `p.${f.source.page}`}
                          {f.source.snippet && (
                            <span className="mt-1 block italic">
                              “{f.source.snippet.slice(0, 140)}
                              {f.source.snippet.length > 140 ? "…" : ""}”
                            </span>
                          )}
                        </span>
                      ) : (
                        <span className="italic text-zinc-400">no source</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}

        {!result && !loading && !error && (
          <EmptyState message="Pick a document, define a schema, and extract structured fields." />
        )}

        {docs.length === 0 && !error && (
          <p className="text-xs text-zinc-400">
            No processed documents yet — upload some in{" "}
            <Link href="/documents" className="text-indigo-600 hover:underline">Documents</Link>.
          </p>
        )}
      </div>
    </AppShell>
  );
}
