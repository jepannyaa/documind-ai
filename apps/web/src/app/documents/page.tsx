"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import Link from "next/link";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Button,
  Card,
  Input,
  Select,
  StatusBadge,
  ErrorState,
  EmptyState,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type { DocumentSummary } from "@/lib/types";

function formatBytes(n?: number) {
  if (!n || n <= 0) return "—";
  const units = ["B", "KB", "MB", "GB"];
  const i = Math.min(Math.floor(Math.log(n) / Math.log(1024)), units.length - 1);
  return `${(n / 1024 ** i).toFixed(1)} ${units[i]}`;
}

export default function DocumentsPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [status, setStatus] = useState("");
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [deleting, setDeleting] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const pollRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const load = useCallback(
    async (opts?: { status?: string; q?: string }) => {
      setLoading(true);
      setError(null);
      try {
        const res = await api.listDocuments({
          status: opts?.status || undefined,
          q: opts?.q || undefined,
        });
        setDocs(res.items ?? []);
      } catch (e) {
        if (e instanceof UnauthorizedError) throw e;
        setError(
          e instanceof Error && e.message === "Backend unreachable"
            ? "Backend unreachable — cannot load documents."
            : e instanceof Error
              ? e.message
              : "Failed to load documents"
        );
      } finally {
        setLoading(false);
      }
    },
    []
  );

  useEffect(() => {
    if (!ready) return;
    load({ status, q: search });
  }, [ready, status, search, load]);

  // Poll while any document is pending/processing
  useEffect(() => {
    const active = docs.some(
      (d) => d.status === "processing" || d.status === "pending"
    );
    if (active && !pollRef.current) {
      pollRef.current = setInterval(() => load({ status, q: search }), 3000);
    } else if (!active && pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
        pollRef.current = null;
      }
    };
  }, [docs, status, search, load]);

  async function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return;
    setUploading(true);
    setError(null);
    try {
      await api.uploadDocuments(Array.from(files));
      await load({ status, q: search });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  }

  async function deleteSelected() {
    if (selected.size === 0) return;
    if (!confirm(`Delete ${selected.size} document(s)? This cannot be undone.`))
      return;
    setDeleting(true);
    setError(null);
    try {
      for (const id of selected) await api.deleteDocument(id);
      setSelected(new Set());
      await load({ status, q: search });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    } finally {
      setDeleting(false);
    }
  }

  function toggle(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-semibold">Documents</h2>
          <div className="flex gap-2">
            {selected.size > 0 && (
              <Button variant="danger" size="sm" loading={deleting} onClick={deleteSelected}>
                Delete ({selected.size})
              </Button>
            )}
            <Button
              size="sm"
              loading={uploading}
              onClick={() => inputRef.current?.click()}
            >
              Upload
            </Button>
          </div>
        </div>

        <input
          ref={inputRef}
          type="file"
          multiple
          hidden
          accept=".pdf,.docx,.xlsx,.xls,.png,.jpg,.jpeg,.tif,.tiff,.txt,.csv"
          onChange={(e) => handleFiles(e.target.files)}
        />

        {error && <ErrorState message={error} onRetry={() => load({ status, q: search })} />}

        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setDragOver(false);
            handleFiles(e.dataTransfer.files);
          }}
          className={`flex cursor-pointer flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed p-8 text-center transition-colors ${
            dragOver
              ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-950/40"
              : "border-zinc-300 dark:border-zinc-700"
          }`}
          onClick={() => inputRef.current?.click()}
        >
          {uploading ? (
            <p className="text-sm text-indigo-600 dark:text-indigo-400">
              Uploading & processing…
            </p>
          ) : (
            <>
              <p className="text-sm font-medium">Drag & drop files here</p>
              <p className="text-xs text-zinc-500 dark:text-zinc-400">
                or click to browse — PDF, DOCX, XLSX, images, TXT, CSV (bulk supported)
              </p>
            </>
          )}
        </div>

        <div className="flex flex-wrap gap-2">
          <Input
            placeholder="Search documents…"
            className="max-w-xs"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && setSearch(q)}
          />
          <Button variant="secondary" size="md" onClick={() => setSearch(q)}>
            Search
          </Button>
          <Select
            className="max-w-[180px]"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="processing">Processing</option>
            <option value="processed">Processed</option>
            <option value="failed">Failed</option>
          </Select>
        </div>

        {loading ? (
          <PageSpinner />
        ) : docs.length === 0 ? (
          <EmptyState message="No documents found." />
        ) : (
          <Card className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-zinc-200 text-left text-xs uppercase tracking-wide text-zinc-500 dark:border-zinc-800 dark:text-zinc-400">
                  <th className="w-10 px-4 py-3"></th>
                  <th className="px-4 py-3">Name</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3">Uploaded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-zinc-100 dark:divide-zinc-800">
                {docs.map((d) => (
                  <tr key={d.id} className="hover:bg-zinc-50 dark:hover:bg-zinc-800/50">
                    <td className="px-4 py-3">
                      <input
                        type="checkbox"
                        checked={selected.has(d.id)}
                        onChange={() => toggle(d.id)}
                        aria-label={`Select ${d.filename}`}
                      />
                    </td>
                    <td className="max-w-[280px] truncate px-4 py-3 font-medium">
                      <Link href={`/documents/${d.id}`} className="hover:text-indigo-600 hover:underline">
                        {d.title || d.filename}
                      </Link>
                    </td>
                    <td className="px-4 py-3"><StatusBadge status={d.status} /></td>
                    <td className="px-4 py-3 text-zinc-500 dark:text-zinc-400">{formatBytes(d.size_bytes)}</td>
                    <td className="px-4 py-3 text-zinc-500 dark:text-zinc-400">
                      {new Date(d.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
