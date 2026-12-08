"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { debugAvailable, debugStore, type DebugEvent } from "@/lib/debug";

const EMPTY: readonly DebugEvent[] = [];
const serverSnapshot = () => EMPTY;

export function DebugPanel() {
  const events = useSyncExternalStore(
    debugStore.subscribe,
    debugStore.getSnapshot,
    serverSnapshot,
  );
  const [open, setOpen] = useState(false);
  const [now, setNow] = useState(0);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!open) return;
    const timer = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(timer);
  }, [open]);
  if (!debugAvailable) return null;

  const active = new Map<string, DebugEvent>();
  for (const event of events) {
    const id = event.data.debug_id;
    if (typeof id !== "string") continue;
    if (event.kind === "request") active.set(id, event);
    if (event.kind === "response") active.delete(id);
  }
  const errors = events.filter(
    (event) => event.data.error_code || Number(event.data.http_status) >= 400,
  ).length;
  const mode =
    process.env.NEXT_PUBLIC_MOCK === "1"
      ? "Mock"
      : process.env.NEXT_PUBLIC_DEMO === "0"
        ? "Real AI"
        : "Demo";

  async function copy() {
    try {
      await navigator.clipboard.writeText(
        JSON.stringify({ version: 1, mode, events }, null, 2),
      );
      setCopied(true);
    } catch {
      setCopied(false);
    }
  }

  return (
    <aside className="fixed right-3 bottom-3 z-[100] max-w-[calc(100vw-1.5rem)] font-mono text-xs">
      {open && (
        <section
          id="developer-debug"
          aria-label="Developer debug panel"
          className="mb-2 w-[29rem] max-w-full rounded-xl border border-slate-600 bg-slate-950 p-3 text-slate-100 shadow-2xl"
        >
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-bold">Live debug · {mode}</h2>
            <button
              type="button"
              onClick={() => setOpen(false)}
              className="rounded px-2 py-1 hover:bg-slate-800"
              aria-label="Close developer debug panel"
            >
              Close
            </button>
          </div>
          <p className="my-2 text-slate-400">
            Last 200 events · this tab only. No tokens, audio, transcripts or
            answer values. Internal inference stages are not streamed.
          </p>
          <div className="mb-2 flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                debugStore.clear();
                setCopied(false);
              }}
              className="rounded border border-slate-600 px-2 py-1"
            >
              Clear
            </button>
            <button
              type="button"
              onClick={copy}
              className="rounded border border-slate-600 px-2 py-1"
            >
              {copied ? "Copied" : "Copy trace"}
            </button>
            <span className="ml-auto">
              {active.size} pending · {errors} errors
            </span>
          </div>
          {[...active.values()].map((event) => (
            <p
              key={event.id}
              className="mb-1 rounded bg-amber-950 p-2 text-amber-200"
            >
              Waiting {event.data.debug_id} · {String(event.data.endpoint)} ·{" "}
              {Math.max(0, (now || event.time) - event.time) / 1000}s
            </p>
          ))}
          <ol
            className="max-h-[55vh] space-y-2 overflow-y-auto overscroll-contain"
            aria-label="Debug events, newest first"
          >
            {[...events].reverse().map((event) => (
              <li key={event.id} className="rounded bg-slate-900 p-2">
                <div
                  className={
                    event.data.error_code ||
                    Number(event.data.http_status) >= 400
                      ? "text-red-300"
                      : "text-cyan-300"
                  }
                >
                  {new Date(event.time).toLocaleTimeString()} · {event.kind}{" "}
                  {event.data.debug_id}
                </div>
                <pre className="mt-1 whitespace-pre-wrap break-all">
                  {JSON.stringify(event.data, null, 2)}
                </pre>
              </li>
            ))}
          </ol>
          {events.length === 0 && (
            <p className="py-4 text-slate-400">
              Use the app to see recording, request and language-detection
              events.
            </p>
          )}
        </section>
      )}
      <div className="flex justify-end">
        <button
          type="button"
          aria-expanded={open}
          aria-controls="developer-debug"
          onClick={() => setOpen(!open)}
          className="rounded-full border border-slate-500 bg-slate-950 px-4 py-3 text-slate-100 shadow-lg"
        >
          {open
            ? "Hide debug"
            : `Debug${active.size ? ` · ${active.size} pending` : ""}`}
        </button>
      </div>
    </aside>
  );
}
