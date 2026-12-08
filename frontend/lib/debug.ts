// Safe, bounded developer trace. Never accept request bodies, headers or text.
export type DebugKind = "ui" | "recorder" | "request" | "response" | "playback";
type Value = string | number | boolean | null;
export type DebugEvent = Readonly<{
  id: number;
  time: number;
  kind: DebugKind;
  data: Readonly<Record<string, Value>>;
}>;

export const debugAvailable =
  process.env.NODE_ENV === "development" ||
  process.env.NEXT_PUBLIC_DEBUG_PANEL === "1";

const BOOLEANS = new Set([
  "busy",
  "supported",
  "needs_manual_selection",
  "needs_confirmation",
  "has_pending_answer",
  "uncertainty_explicit",
  "patient_confirmed",
]);
const NUMBERS = new Set([
  "duration_ms",
  "bytes",
  "http_status",
  "score",
  "runner_up_score",
  "score_margin",
  "speech_seconds",
  "selection_ms",
  "classifier_ms",
  "model_load_ms",
  "preprocess_ms",
  "language_revision",
  "question_revision",
  "pending_revision",
  "answered",
  "total",
  "issues_count",
  "whisper_ms",
  "translator_ms",
  "qwen_ms",
  "server_total_ms",
]);
const ENUMS: Record<string, readonly string[]> = {
  screen: ["consent", "language", "question", "confirm", "done", "stopped"],
  mode: ["real-ai", "demo", "mock"],
  state: [
    "idle",
    "starting",
    "recording",
    "detecting",
    "confirming",
    "speaking",
    "listening",
    "processing",
    "clarifying",
    "retry",
    "complete",
    "error",
    "awaiting_answer_confirmation",
    "correcting",
    "manual_input",
  ],
  event: [
    "start_requested",
    "recording_started",
    "stop_requested",
    "discarded",
    "clip_ready",
    "error",
    "playing",
    "stopped",
    "failed",
    "fallback",
  ],
  source: ["backend", "test_tone"],
  method: ["GET", "POST"],
  language: ["en", "zh", "ms", "ta", "bn", "tl", "id"],
  status: [
    "active",
    "stopped",
    "complete",
    "ok",
    "saved",
    "retry",
    "clarify",
    "unresolved",
    "pending_confirmation",
    "rejected",
    "provisional",
  ],
};

export function endpointTemplate(path: string) {
  // Drop session, pending-answer, prompt and question identifiers entirely.
  const clean = path.split("?")[0];
  if (clean === "sessions") return "/sessions";
  const match = /^sessions\/[^/]+(?:\/(.*))?$/.exec(clean);
  if (!match) return "/unknown";
  const tail = match[1];
  if (!tail) return "/sessions/:session";
  if (/^(detect-language|confirm-language|answers|stop|review)$/.test(tail)) {
    return `/sessions/:session/${tail}`;
  }
  if (/^answers\/[^/]+\/(confirm|corrections)$/.test(tail)) {
    return `/sessions/:session/answers/:pending/${tail.split("/")[2]}`;
  }
  if (/^questions\/[^/]+\/decision$/.test(tail)) {
    return "/sessions/:session/questions/:question/decision";
  }
  if (/^prompts\/[^/]+\/audio$/.test(tail)) {
    return "/sessions/:session/prompts/:prompt/audio";
  }
  return "/unknown";
}

export function safeDebugData(input: unknown): Record<string, Value> {
  const result: Record<string, Value> = {};
  if (!input || typeof input !== "object") return result;
  for (const [key, value] of Object.entries(input)) {
    if (BOOLEANS.has(key) && typeof value === "boolean") result[key] = value;
    else if (
      NUMBERS.has(key) &&
      typeof value === "number" &&
      Number.isFinite(value)
    ) {
      result[key] = Math.round(value * 10000) / 10000;
    } else if (
      Object.hasOwn(ENUMS, key) &&
      typeof value === "string" &&
      ENUMS[key].includes(value)
    ) {
      result[key] = value;
    } else if (key === "language" && value === null) result[key] = null;
    else if (
      key === "debug_id" &&
      typeof value === "string" &&
      /^r\d+$/.test(value)
    ) {
      result[key] = value;
    } else if (key === "endpoint" && typeof value === "string") {
      result[key] = endpointTemplate(value.replace(/^\//, ""));
    } else if (
      key === "error_code" &&
      typeof value === "string" &&
      /^[a-z][a-z0-9_:.-]{0,79}$/.test(value)
    ) {
      result[key] = value;
    } else if (
      key === "detected_label" &&
      typeof value === "string" &&
      /^[a-z]{2,3}: [A-Za-z ()'-]{1,60}$/.test(value)
    ) {
      result[key] = value;
    } else if (
      key === "mime" &&
      typeof value === "string" &&
      /^(audio\/[a-z0-9.+-]+)(;[a-z0-9=.; -]+)?$/.test(value)
    ) {
      result[key] = value.slice(0, 100);
    }
  }
  return result;
}

export function responseDebugData(input: unknown) {
  if (!input || typeof input !== "object") return {};
  const body = input as Record<string, unknown>;
  const pending = body.pending_answer as Record<string, unknown> | undefined;
  const progress = body.progress as Record<string, unknown> | undefined;
  const interpretation = pending?.provisional_interpretation as
    Record<string, unknown> | undefined;
  const uncertainty = interpretation?.uncertainty as
    Record<string, unknown> | undefined;
  const error = body.error;
  return safeDebugData({
    status: body.status,
    language: body.language,
    score: body.score,
    runner_up_score: body.runner_up_score,
    score_margin: body.score_margin,
    speech_seconds: body.speech_seconds,
    selection_ms: body.selection_ms,
    classifier_ms: body.classifier_ms,
    model_load_ms: body.model_load_ms,
    preprocess_ms: body.preprocess_ms,
    supported: body.supported,
    detected_label: body.detected_label,
    needs_manual_selection: body.needs_manual_selection,
    needs_confirmation: body.needs_confirmation,
    language_revision: body.language_revision,
    question_revision: body.question_revision,
    has_pending_answer: Boolean(pending),
    pending_revision: pending?.revision,
    answered: progress?.answered,
    total: progress?.total,
    uncertainty_explicit: uncertainty?.explicit,
    issues_count: Array.isArray(pending?.validation_issues)
      ? pending.validation_issues.length
      : undefined,
    error_code: typeof error === "string" ? error : undefined,
  });
}

export function createDebugStore(limit = 200) {
  let events: readonly DebugEvent[] = [];
  let sequence = 0;
  const listeners = new Set<() => void>();
  return {
    getSnapshot: () => events,
    subscribe(listener: () => void) {
      listeners.add(listener);
      return () => {
        listeners.delete(listener);
      };
    },
    push(kind: DebugKind, input: unknown) {
      const data = Object.freeze(safeDebugData(input));
      events = [
        ...events,
        Object.freeze({ id: ++sequence, time: Date.now(), kind, data }),
      ].slice(-limit);
      listeners.forEach((listener) => listener());
    },
    clear() {
      events = [];
      listeners.forEach((listener) => listener());
    },
  };
}

export const debugStore = createDebugStore();
let requestSequence = 0;
export const nextDebugRequest = () => `r${++requestSequence}`;
export function debugEvent(kind: DebugKind, data: unknown) {
  if (debugAvailable && typeof window !== "undefined")
    debugStore.push(kind, data);
}
