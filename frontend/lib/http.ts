// Real backend client (R3-04). Same shape as lib/mock.ts.
import { ApiFailure, type Api } from "./types.ts";
import {
  debugAvailable,
  debugEvent,
  endpointTemplate,
  nextDebugRequest,
  responseDebugData,
} from "./debug.ts";

const KEY = "lantern-session";
// randomUUID is missing on plain-http LAN addresses, so avoid it.
const requestId = () =>
  `${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`;

type Saved = { id: string; token: string };

// Tab-scoped so a refresh can resume; storage may be blocked, so never rely on it.
function load(): Saved | null {
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) ?? "null");
    return saved &&
      typeof saved.id === "string" &&
      typeof saved.token === "string" &&
      saved.id &&
      saved.token
      ? saved
      : null;
  } catch {
    return null;
  }
}
function store(saved: Saved | null) {
  try {
    if (saved) sessionStorage.setItem(KEY, JSON.stringify(saved));
    else sessionStorage.removeItem(KEY);
  } catch {}
}

export const hasSavedSession = () => load() !== null;
export const forgetSession = () => store(null);

export function createHttpApi(): Api {
  let session = load();
  let languageRevision = 0;
  // The same action retried after a lost response reuses its request ID.
  const unfinished = new Map<string, string>();
  // New audio of the same byte length must never reuse another clip's key.
  const audioIds = new WeakMap<Blob, string>();
  function audioId(audio: Blob) {
    let id = audioIds.get(audio);
    if (!id) {
      id = requestId();
      audioIds.set(audio, id);
    }
    return id;
  }

  async function fetchOk(path: string, init: RequestInit = {}) {
    const debugId = nextDebugRequest();
    const started = performance.now();
    const endpoint = endpointTemplate(path);
    const audio = init.body instanceof FormData ? init.body.get("audio") : null;
    debugEvent("request", {
      debug_id: debugId,
      endpoint,
      method: init.method || "GET",
      ...(audio instanceof Blob ? { bytes: audio.size, mime: audio.type } : {}),
    });
    let response: Response;
    try {
      response = await fetch(`/api/voice/${path}`, {
        ...init,
        signal: init.signal
          ? AbortSignal.any([init.signal, AbortSignal.timeout(170_000)])
          : AbortSignal.timeout(170_000),
        headers: {
          ...init.headers,
          ...(session && { authorization: `Bearer ${session.token}` }),
        },
      });
    } catch {
      debugEvent("response", {
        debug_id: debugId,
        endpoint,
        http_status: 0,
        duration_ms: performance.now() - started,
        error_code: "network_error",
      });
      throw new ApiFailure(0);
    }
    let summary = {};
    // A clone preserves the original body and the existing public-client behavior.
    if (
      debugAvailable &&
      typeof window !== "undefined" &&
      response.headers.get("content-type")?.includes("application/json")
    ) {
      try {
        summary = responseDebugData(await response.clone().json());
      } catch {
        /* No raw error/response text in the trace. */
      }
    }
    debugEvent("response", {
      debug_id: debugId,
      endpoint,
      http_status: response.status,
      duration_ms: performance.now() - started,
      ...summary,
    });
    if (!response.ok) throw new ApiFailure(response.status);
    return response;
  }

  async function send<T>(path: string, body?: object | FormData): Promise<T> {
    if (!session) throw new ApiFailure(401);
    const form = body instanceof FormData;
    const response = await fetchOk(`sessions/${session.id}${path}`, {
      method: body ? "POST" : "GET",
      headers: body && !form ? { "content-type": "application/json" } : {},
      body: form ? body : body && JSON.stringify(body),
    });
    const result = await response.json();
    if (typeof result.language_revision === "number") {
      // A cancelled detection may arrive after a manual confirmation.
      languageRevision = Math.max(languageRevision, result.language_revision);
    }
    return result as T;
  }

  async function once<T>(
    action: string,
    run: (id: string) => Promise<T>,
  ): Promise<T> {
    const id = unfinished.get(action) ?? requestId();
    unfinished.set(action, id);
    try {
      const result = await run(id);
      unfinished.delete(action);
      return result;
    } catch (error) {
      if (
        error instanceof ApiFailure &&
        error.status >= 400 &&
        error.status < 500 &&
        error.status !== 408 &&
        error.status !== 429
      )
        unfinished.delete(action);
      throw error;
    }
  }

  function upload(audio: Blob, extra: Record<string, string> = {}) {
    const form = new FormData();
    form.append("audio", audio, "answer");
    for (const [key, value] of Object.entries(extra)) form.append(key, value);
    return form;
  }

  return {
    async createSession(intake = false) {
      session = null;
      store(null);
      unfinished.clear();
      const response = await fetchOk("sessions", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          survey_id: "patient_history",
          consent: true,
          ...(intake && { survey_version: "0.3-draft" }),
        }),
      });
      const made = await response.json();
      session = { id: made.session_id, token: made.session_token };
      store(session);
      return made.reply ?? null;
    },
    view: () => send(""),
    review: () => send("/review"),
    detectLanguage: (audio) => send("/detect-language", upload(audio)),
    confirmLanguage: (language) =>
      send("/confirm-language", {
        language,
        source: "manual",
        expected_language_revision: languageRevision,
      }),
    selectRespondent: (respondent) =>
      send("/respondent", { respondent, language_revision: languageRevision }),
    submitPain: (question_revision, entry) =>
      once(`pain|${question_revision}|${JSON.stringify(entry)}`, (request_id) =>
        send("/pain", { ...entry, question_revision, request_id }),
      ),
    bedside: (question) => send("/bedside", { question }),
    answer: (questionId, audio) =>
      once(`answer|${questionId}|${audioId(audio)}`, (request_id) =>
        send(
          "/answers",
          upload(audio, { question_id: questionId, request_id }),
        ),
      ),
    answerText: (questionId, revision, nativeText) =>
      once(`text|${questionId}|${revision}|${nativeText}`, (request_id) =>
        send(`/questions/${questionId}/text`, {
          question_revision: revision,
          native_text: nativeText,
          request_id,
        }),
      ),
    decide: (id, revision, action) =>
      once(`decide|${id}|${revision}|${action}`, (request_id) =>
        send(`/answers/${id}/confirm`, { revision, action, request_id }),
      ),
    correct: (id, revision, nativeText) =>
      once(`correct|${id}|${revision}|${nativeText}`, (request_id) =>
        send(`/answers/${id}/corrections`, {
          revision,
          native_text: nativeText,
          request_id,
        }),
      ),
    decideQuestion: (questionId, revision, action) =>
      once(`question|${questionId}|${revision}|${action}`, (request_id) =>
        send(`/questions/${questionId}/decision`, {
          question_revision: revision,
          action,
          request_id,
        }),
      ),
    async promptAudio(promptId, signal) {
      if (!session) throw new ApiFailure(401);
      const response = await fetchOk(
        `sessions/${session.id}/prompts/${promptId}/audio`,
        { signal },
      );
      return response.blob();
    },
    async stop() {
      if (session) await send("/stop", {});
    },
  };
}
