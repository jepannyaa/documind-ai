"use client";

import { useEffect, useState, useCallback } from "react";
import { useParams, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Badge,
  Button,
  Card,
  CitationChip,
  ErrorState,
  StatusBadge,
  Textarea,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { AskResponse, DocumentDetail } from "@/lib/types";

export default function DocumentDetailPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const params = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const pageParam = searchParams.get("page");

  const [doc, setDoc] = useState<DocumentDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState<"text" | "summary" | "entities">("text");

  const [question, setQuestion] = useState("");
  const [asking, setAsking] = useState(false);
  const [answers, setAnswers] = useState<AskResponse[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setDoc(await api.getDocument(params.id));
    } catch (e) {
      if (e instanceof UnauthorizedError) throw e;
      setError(e instanceof Error ? e.message : "Failed to load document");
    } finally {
      setLoading(false);
    }
  }, [params.id]);

  useEffect(() => {
    if (!ready) return;
    load();
  }, [ready, load]);

  // Poll processing status
  useEffect(() => {
    if (!doc || (doc.status !== "processing" && doc.status !== "pending")) return;
    const t = setInterval(() => {
      api.getDocument(params.id).then(setDoc).catch(() => {});
    }, 3000);
    return () => clearInterval(t);
  }, [doc, params.id]);

  async function ask(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await api.askDocument(params.id, question.trim());
      setAnswers((prev) => [...prev, res]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ask failed");
    } finally {
      setAsking(false);
    }
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  if (loading) return <AppShell><PageSpinner /></AppShell>;
  if (error || !doc)
    return (
      <AppShell>
        <ErrorState message={error || "Document not found"} onRetry={load} />
      </AppShell>
    );

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-2xl font-semibold">{doc.title || doc.filename}</h2>
            <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-zinc-500 dark:text-zinc-400">
              <StatusBadge status={doc.status} />
              {doc.page_count !== undefined && <span>{doc.page_count} pages</span>}
              {doc.size_bytes !== undefined && <span>{doc.size_bytes} bytes</span>}
              <span>{new Date(doc.created_at).toLocaleString()}</span>
              {pageParam && <span>referenced page {pageParam}</span>}
            </div>
          </div>
          <Link href="/documents">
            <Button variant="secondary" size="sm">← Back</Button>
          </Link>
        </div>

        {doc.status === "processing" || doc.status === "pending" ? (
          <Card className="p-6 text-sm text-amber-600 dark:text-amber-400">
            Processing document… this page updates automatically.
          </Card>
        ) : doc.status === "failed" ? (
          <Card className="p-6 text-sm text-red-600 dark:text-red-400">
            Processing failed{doc.error_message ? `: ${doc.error_message}` : "."}
          </Card>
        ) : (
          <>
            {/* Tabs */}
            <div className="flex gap-1 border-b border-zinc-200 dark:border-zinc-800">
              {(["text", "summary", "entities"] as const).map((t) => (
                <button
                  key={t}
                  onClick={() => setTab(t)}
                  className={`rounded-t-lg px-4 py-2 text-sm capitalize transition-colors ${
                    tab === t
                      ? "border-b-2 border-indigo-600 font-medium text-indigo-600 dark:text-indigo-400"
                      : "text-zinc-500 hover:text-zinc-900 dark:hover:text-zinc-100"
                  }`}
                >
                  {t}
                </button>
              ))}
            </div>

            <Card className="p-5">
              {tab === "text" && (
                <pre className="max-h-[500px] overflow-auto whitespace-pre-wrap text-sm leading-relaxed text-zinc-700 dark:text-zinc-300">
                  {doc.extracted_text || "No extracted text available."}
                </pre>
              )}
              {tab === "summary" && (
                <p className="text-sm leading-relaxed text-zinc-700 dark:text-zinc-300">
                  {doc.summary || "No AI summary available."}
                </p>
              )}
              {tab === "entities" && (
                <div className="flex flex-wrap gap-2">
                  {(doc.entities ?? []).length === 0 ? (
                    <p className="text-sm text-zinc-500 dark:text-zinc-400">
                      No entities extracted.
                    </p>
                  ) : (
                    (doc.entities ?? []).map((en, i) => (
                      <span
                        key={i}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-200 bg-zinc-50 px-2.5 py-1 text-xs dark:border-zinc-700 dark:bg-zinc-800"
                      >
                        <Badge tone="indigo">{en.type}</Badge>
                        <span className="max-w-[240px] truncate">{en.text}</span>
                        {en.confidence !== undefined && (
                          <span className="text-zinc-400">
                            {(en.confidence * 100).toFixed(0)}%
                          </span>
                        )}
                      </span>
                    ))
                  )}
                </div>
              )}
            </Card>

            {/* Ask AI */}
            <Card className="p-5">
              <h3 className="text-sm font-semibold">Ask AI about this document</h3>
              <form onSubmit={ask} className="mt-3 space-y-3">
                <Textarea
                  rows={2}
                  placeholder="e.g. What are the key terms and conditions?"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                />
                <Button type="submit" size="sm" loading={asking} disabled={!question.trim()}>
                  Ask
                </Button>
              </form>
              <div className="mt-4 space-y-4">
                {answers.length === 0 && (
                  <p className="text-xs text-zinc-400">No answers yet.</p>
                )}
                {answers.map((a, i) => (
                  <div key={i} className="rounded-lg bg-zinc-50 p-4 dark:bg-zinc-800/60">
                    <p className="text-sm leading-relaxed">{a.answer}</p>
                    {(a.citations ?? []).length > 0 && (
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {a.citations!.map((c, j) => (
                          <CitationChip
                            key={j}
                            documentId={c.document_id}
                            documentName={c.document_name}
                            page={c.page}
                          />
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          </>
        )}
      </div>
    </AppShell>
  );
}
