"use client";

import { useEffect, useState, useCallback, useRef } from "react";
import { api, UnauthorizedError } from "@/lib/api";
import {
  AppShell,
  Button,
  Card,
  CitationChip,
  EmptyState,
  ErrorState,
  Textarea,
} from "@/components/ui";
import { PageSpinner } from "@/components/Spinner";
import { useRedirectIfAuthed, useRequireAuth } from "@/lib/hooks";
import type {
  ChatMessage,
  Conversation,
  DocumentSummary,
} from "@/lib/types";

export default function ChatPage() {
  useRequireAuth();
  const { ready } = useRedirectIfAuthed();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [selectedDocs, setSelectedDocs] = useState<Set<string>>(new Set());
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [loadingThread, setLoadingThread] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = useCallback(async () => {
    try {
      const list = await api.listConversations();
      setConversations(list ?? []);
    } catch (e) {
      if (e instanceof UnauthorizedError) throw e;
      setError(e instanceof Error ? e.message : "Failed to load conversations");
    }
  }, []);

  useEffect(() => {
    if (!ready) return;
    loadConversations();
    api
      .listDocuments({})
      .then((r) => setDocs(r.items ?? []))
      .catch(() => {});
  }, [ready, loadConversations]);

  useEffect(() => {
    if (!activeId) {
      setMessages([]);
      return;
    }
    setLoadingThread(true);
    api
      .listMessages(activeId)
      .then((m) => setMessages(m ?? []))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load messages"))
      .finally(() => setLoadingThread(false));
  }, [activeId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function newConversation() {
    setError(null);
    try {
      const conv = await api.createConversation({
        title: `Chat ${new Date().toLocaleString()}`,
      });
      setConversations((prev) => [conv, ...prev]);
      setActiveId(conv.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create conversation");
    }
  }

  async function removeConversation(id: string) {
    if (!confirm("Delete this conversation?")) return;
    try {
      await api.deleteConversation(id);
      if (activeId === id) setActiveId(null);
      loadConversations();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to delete");
    }
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    let convId = activeId;
    setError(null);
    try {
      if (!convId) {
        const conv = await api.createConversation({
          title: input.trim().slice(0, 60),
          document_ids: Array.from(selectedDocs),
        });
        convId = conv.id;
        setConversations((prev) => [conv, ...prev]);
        setActiveId(conv.id);
      }
      const userMsg: ChatMessage = {
        id: `local-${Date.now()}`,
        role: "user",
        content: input.trim(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setInput("");
      setSending(true);
      const reply = await api.sendMessage(
        convId,
        userMsg.content,
        Array.from(selectedDocs)
      );
      setMessages((prev) => [...prev, reply]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send message");
    } finally {
      setSending(false);
    }
  }

  function toggleDoc(id: string) {
    setSelectedDocs((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  if (!ready) return <AppShell><PageSpinner /></AppShell>;

  return (
    <AppShell>
      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 lg:grid-cols-[260px_1fr]">
        {/* Sidebar: conversations + doc picker */}
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">Conversations</h2>
            <Button size="sm" onClick={newConversation}>+ New</Button>
          </div>
          <Card className="max-h-64 overflow-y-auto divide-y divide-zinc-100 dark:divide-zinc-800">
            {conversations.length === 0 && (
              <p className="p-4 text-xs text-zinc-400">No conversations yet.</p>
            )}
            {conversations.map((c) => (
              <div
                key={c.id}
                className={`group flex items-center justify-between px-3 py-2 text-sm ${
                  activeId === c.id
                    ? "bg-indigo-50 dark:bg-indigo-950/50"
                    : "hover:bg-zinc-50 dark:hover:bg-zinc-800/60"
                }`}
              >
                <button
                  onClick={() => setActiveId(c.id)}
                  className="min-w-0 flex-1 truncate text-left"
                >
                  {c.title}
                </button>
                <button
                  onClick={() => removeConversation(c.id)}
                  className="ml-2 hidden text-xs text-red-500 hover:underline group-hover:block"
                  aria-label="Delete conversation"
                >
                  ✕
                </button>
              </div>
            ))}
          </Card>

          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-zinc-500 dark:text-zinc-400">
              Context documents ({selectedDocs.size})
            </h3>
            <Card className="max-h-64 overflow-y-auto divide-y divide-zinc-100 dark:divide-zinc-800">
              {docs.length === 0 && (
                <p className="p-4 text-xs text-zinc-400">
                  No processed documents. Upload some first.
                </p>
              )}
              {(docs ?? [])
                .filter((d) => d.status === "processed")
                .map((d) => (
                  <label
                    key={d.id}
                    className="flex cursor-pointer items-center gap-2 px-3 py-2 text-sm hover:bg-zinc-50 dark:hover:bg-zinc-800/60"
                  >
                    <input
                      type="checkbox"
                      checked={selectedDocs.has(d.id)}
                      onChange={() => toggleDoc(d.id)}
                    />
                    <span className="truncate">{d.title || d.filename}</span>
                  </label>
                ))}
            </Card>
          </div>
        </div>

        {/* Thread */}
        <div className="flex min-h-[70vh] flex-col">
          {error && <ErrorState message={error} />}
          <Card className="flex flex-1 flex-col overflow-hidden">
            <div className="flex-1 space-y-4 overflow-y-auto p-5">
              {loadingThread ? (
                <PageSpinner />
              ) : messages.length === 0 ? (
                <EmptyState message="Start a conversation. Select context documents on the left to ground the AI in your files." />
              ) : (
                messages.map((m) => (
                  <div
                    key={m.id}
                    className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
                  >
                    <div
                      className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${
                        m.role === "user"
                          ? "bg-indigo-600 text-white"
                          : "bg-zinc-100 text-zinc-800 dark:bg-zinc-800 dark:text-zinc-200"
                      }`}
                    >
                      <p className="whitespace-pre-wrap">{m.content}</p>
                      {(m.citations ?? []).length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {m.citations!.map((c, i) => (
                            <CitationChip
                              key={i}
                              documentId={c.document_id}
                              documentName={c.document_name}
                              page={c.page}
                            />
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))
              )}
              {sending && (
                <p className="text-xs text-zinc-400">AI is thinking…</p>
              )}
              <div ref={bottomRef} />
            </div>
            <form onSubmit={send} className="border-t border-zinc-200 p-4 dark:border-zinc-800">
              <div className="flex gap-2">
                <Textarea
                  rows={1}
                  placeholder="Ask a question…"
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && !e.shiftKey) {
                      e.preventDefault();
                      send(e);
                    }
                  }}
                />
                <Button type="submit" loading={sending} disabled={!input.trim()}>
                  Send
                </Button>
              </div>
            </form>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
