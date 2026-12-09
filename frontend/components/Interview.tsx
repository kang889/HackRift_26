"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { audioCopy } from "@/lib/audio-copy";
import { debugEvent } from "@/lib/debug";
import { createHttpApi, forgetSession, hasSavedSession } from "@/lib/http";
import { intakeCopy } from "@/lib/intake-copy";
import { languageFeedback } from "@/lib/language-feedback";
import { createMockApi } from "@/lib/mock";
import { createPromptAudioCache } from "@/lib/prompt-audio";
import type { PlaybackState } from "@/lib/playback";
import { explainFailure, uiCopy } from "@/lib/ui-copy";
import type { SessionReview } from "@/lib/review";
import { voiceCopy } from "@/lib/voice-copy";
import {
  type AnswerResponse,
  type Api,
  ApiFailure,
  type Language,
  LANGUAGES,
  type PendingAction,
  type PendingAnswer,
  type PainEntry,
  type Progress,
  type Question,
  type QuestionAction,
  type SessionView,
  type UiState,
} from "@/lib/types";
import { useRecorder } from "@/lib/use-recorder";
import { useLanguageRecorder } from "@/lib/use-language-recorder";
import { ClipCheck } from "./ClipCheck";
import { TalkButton } from "./TalkButton";
import { TypedAnswer } from "./TypedAnswer";
import { ConversationHistory } from "./ConversationHistory";
import { Mascot } from "./mascot/Mascot";
import { IntakeGuide } from "./IntakeGuide";
import { shellCopy } from "@/lib/shell-copy";
import { OnsetInputs } from "./OnsetInputs";
import { MeetLantern } from "./MeetLantern";
import { Onboarding } from "./Onboarding";
import { SampleAttachment } from "./SampleAttachment";
import { HistoryChoice, isHistoryQuestion } from "./HistoryChoice";
import { emptyPain, PainForm, PainSelection } from "./PainForm";
import { PromptPlayer, type PromptControls } from "./PromptPlayer";
import { ParamedicSummary } from "./ParamedicSummary";
import { ReviewForm } from "./ReviewForm";

type Screen =
  | "consent"
  | "onboarding"
  | "language"
  | "respondent"
  | "question"
  | "confirm"
  | "done"
  | "stopped";
type Notice = { tone: "saved" | "open"; text: string } | null;

// NEXT_PUBLIC_MOCK=1 runs without a backend. Set NEXT_PUBLIC_DEMO=0 once real
// speech models are connected, to drop the "simulated" label and mic check.
const MOCK = process.env.NEXT_PUBLIC_MOCK === "1";
const DEMO = process.env.NEXT_PUBLIC_DEMO !== "0";

const nameOf = (code: Language) =>
  LANGUAGES.find((item) => item.code === code)?.name;

// Figma onset shortcuts. English only until reviewed translations exist.
const ONSET_CHIPS: [string, string][] = [
  ["Now", "It just started."],
  ["15m ago", "It started about 15 minutes ago."],
  ["1h ago", "It started about 1 hour ago."],
  ["Today 8 AM", "It started today at 8 AM."],
  ["Yesterday", "It started yesterday."],
];

const EYEBROW: Record<string, string> = {
  chief_complaint: "What happened",
  onset: "Symptom onset",
  pain_location_severity: "Location",
  past_medical_history: "Medical history",
  medications: "Medication history",
  allergies: "Allergy history",
};

const ENGLISH_NAME: Record<Language, string> = {
  en: "Start in English",
  zh: "Mandarin",
  ms: "Malay",
  ta: "Tamil",
  bn: "Bengali",
  tl: "Tagalog",
  id: "Indonesian",
};

const personIcon = (extra: boolean) => (
  <svg
    aria-hidden="true"
    width="24"
    height="24"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.7"
    strokeLinecap="round"
  >
    <circle cx="10" cy="8" r="3.5" />
    <path d="M3.5 20a6.5 6.5 0 0 1 13 0" />
    {extra && <path d="M19 6v6m-3-3h6" />}
  </svg>
);

function SmallButtons<T extends string>({
  items,
  disabled,
  onPick,
}: {
  items: [T, string][];
  disabled: boolean;
  onPick: (action: T) => void;
}) {
  return (
    <div className="voice-links">
      {items.map(([action, label]) => (
        <button
          key={action}
          type="button"
          className="voice-link"
          disabled={disabled}
          onClick={() => onPick(action)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}

export function Interview() {
  const api = useRef<Api>(null);
  // Bumped by Stop so a late response can never move the screen.
  const run = useRef(0);
  const voiceControls = useRef<PromptControls>(null);
  const [screen, setScreen] = useState<Screen>("consent");
  const [busy, setBusy] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [review, setReview] = useState<SessionReview | null>(null);
  const [failure, setFailure] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [promptId, setPromptId] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [suggestion, setSuggestion] = useState<Language | null>(null);
  const [languageHint, setLanguageHint] = useState<string | null>(null);
  const [question, setQuestion] = useState<Question | null>(null);
  const [prompt, setPrompt] = useState("");
  const [promptLanguage, setPromptLanguage] = useState<Language>("en");
  const [playbackState, setPlaybackState] = useState<PlaybackState>("idle");
  const playing = playbackState === "loading" || playbackState === "playing";
  const orb = useRef<HTMLDivElement>(null);
  const setLevel = useCallback((level: number) => {
    orb.current?.style.setProperty("--voice-level", String(level));
  }, []);
  const [followUp, setFollowUp] = useState<"clarify" | "retry" | null>(null);
  const [pending, setPending] = useState<PendingAnswer | null>(null);
  const [pain, setPain] = useState<PainEntry>(emptyPain);
  const [respondent, setRespondent] = useState<SessionView["respondent"]>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const [met, setMet] = useState(false);
  const [photoOpen, setPhotoOpen] = useState(false);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const [typing, setTyping] = useState<string | null>(null);
  // History question where the patient chose "Yes" and will give details.
  const [detailFor, setDetailFor] = useState<string | null>(null);
  const [notice, setNotice] = useState<Notice>(null);
  // Demo-only playback so you can check what the microphone captured.
  const [clip, setClip] = useState<Blob | null>(null);
  const [resumeFailed, setResumeFailed] = useState(false);
  const [stopStatus, setStopStatus] = useState<
    "idle" | "pending" | "saved" | "failed"
  >("idle");

  // Interview wording follows the chosen language; English until one is chosen.
  const copy = uiCopy(language);
  const voice = voiceCopy(language);

  const client = () =>
    (api.current ??= MOCK ? createMockApi() : createHttpApi());
  const [promptAudio] = useState(() =>
    createPromptAudioCache((id) => client().promptAudio(id)),
  );
  const loadPrompt = useCallback(
    (id: string, signal: AbortSignal) => promptAudio.get(id, signal),
    [promptAudio],
  );

  async function call<T>(request: () => Promise<T>, done: (result: T) => void) {
    const mine = run.current;
    setBusy(true);
    setFailure(null);
    setNotice(null);
    try {
      const result = await request();
      if (mine === run.current) done(result);
    } catch (reason) {
      if (mine !== run.current) return;
      const status = reason instanceof ApiFailure ? reason.status : -1;
      setFailure(explainFailure(status, copy));
      if (status === 401) {
        setReviewOpen(false);
        setReview(null);
        forgetSession();
        api.current = null;
        setScreen("consent");
      } else if (status === 409 || status === 0 || status === 503) {
        // Show what the server really has: a lost reply may have been saved.
        await client()
          .view()
          .then((view) => mine === run.current && restore(view))
          .catch(() => {});
      }
    } finally {
      if (mine === run.current) setBusy(false);
    }
  }

  function showPrompt(reply: Question["reply"]) {
    setPrompt(reply.text);
    setPromptLanguage(reply.language);
    setPromptId(reply.prompt_id);
  }

  function restore(view: SessionView) {
    setProgress(view.progress);
    setPending(view.pending_answer);
    setRespondent(view.respondent);
    if (view.pending_answer?.pain_entry)
      setPain(view.pending_answer.pain_entry);
    setTyping(null);
    setFollowUp(null);
    setNote("");
    if (view.language) setLanguage(view.language);
    if (view.reply) showPrompt(view.reply);
    if (view.status === "complete") {
      setScreen("done");
    } else if (view.status === "stopped") setScreen("stopped");
    else if (view.needs_respondent) setScreen("respondent");
    else if (!view.question) setScreen("language");
    else {
      setQuestion(view.question);
      if (!view.reply) showPrompt(view.question.reply);
      setScreen(view.pending_answer ? "confirm" : "question");
    }
  }

  // Resume after a refresh, and move focus to the new heading for screen readers.
  async function resume() {
    const mine = run.current;
    setBusy(true);
    setFailure(null);
    try {
      const view = await client().view();
      if (mine !== run.current) return;
      setResumeFailed(false);
      restore(view);
    } catch (error) {
      if (mine !== run.current) return;
      if (
        error instanceof ApiFailure &&
        (error.status === 401 || error.status === 404)
      ) {
        forgetSession();
        api.current = null;
        setResumeFailed(false);
        setFailure(copy.sessionGone);
      } else {
        setResumeFailed(true);
        setFailure(copy.resumeFailed);
      }
    } finally {
      if (mine === run.current) setBusy(false);
    }
  }
  useEffect(() => {
    if (MOCK || !hasSavedSession()) return;
    let cancelled = false;
    queueMicrotask(() => {
      if (!cancelled) void resume();
    });
    return () => {
      cancelled = true;
      run.current += 1;
    };
    // Only on first load.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useEffect(() => {
    document
      .querySelector<HTMLElement>(".voice-shell:not([hidden]) main h1")
      ?.focus();
  }, [screen, promptId, reviewOpen]);
  // Fetch each new prompt's audio immediately, so Play starts without waiting.
  useEffect(() => {
    if (!MOCK && promptId) promptAudio.prefetch(promptId);
  }, [promptAudio, promptId]);

  function showQuestion(next: Question) {
    setQuestion(next);
    showPrompt(next.reply);
    setScreen("question");
  }

  function apply(response: AnswerResponse) {
    setProgress(response.progress);
    setPending(response.pending_answer);
    if (response.pending_answer?.pain_entry)
      setPain(response.pending_answer.pain_entry);
    setTyping(null);
    setFollowUp(null);
    setNote("");
    if (response.next_question) {
      showQuestion(response.next_question);
      return;
    }
    setQuestion(
      (old) => old && { ...old, revision: response.question_revision },
    );
    if (response.status === "pending_confirmation") {
      showPrompt(response.reply);
      setScreen("confirm");
    } else if (response.status === "clarify" || response.status === "retry") {
      setFollowUp(response.status);
      showPrompt(response.reply);
      setScreen("question");
    } else if (response.status === "rejected") {
      if (question) showPrompt(question.reply);
      setNote(response.reply.text);
      setScreen("question");
    } else if (response.progress.answered >= response.progress.total) {
      showPrompt(response.reply);
      setScreen("done");
    } else {
      // e.g. retry cap reached: stay on the question, offer the buttons.
      setFollowUp("retry");
      setScreen("question");
    }
  }

  const recorder = useRecorder((audio) => {
    setClip(audio);
    if (screen === "question" && question) {
      call(() => client().answer(question.id, audio), apply);
    }
  }, setLevel);
  const languageRecorder = useLanguageRecorder(
    (audio) => client().detectLanguage(audio),
    (result) => {
      const feedback = languageFeedback(result);
      setSuggestion(feedback.suggestion);
      setLanguageHint(feedback.message);
    },
    setLevel,
  );
  const currentRecorder = screen === "language" ? languageRecorder : recorder;

  function decide(action: PendingAction) {
    if (!pending) return;
    call(
      () => client().decide(pending.id, pending.revision, action),
      (response) => {
        apply(response);
        // Green "Saved" only for a confirmed answer the server saved.
        if (action === "confirm" && response.status === "saved") {
          setNotice({ tone: "saved", text: copy.saved });
        } else if (action !== "reject") {
          setNotice({ tone: "open", text: copy.marked });
        }
      },
    );
  }

  function decideQuestion(action: QuestionAction) {
    if (!question) return;
    recorder.stop(false);
    call(
      () => client().decideQuestion(question.id, question.revision, action),
      (response) => {
        apply(response);
        // "None" only stages a draft; the patient still has to confirm it.
        if (action !== "none") setNotice({ tone: "open", text: copy.marked });
      },
    );
  }

  function chooseLanguage(code: Language) {
    voiceControls.current?.unlock();
    voiceControls.current?.stop();
    recorder.stop(false);
    languageRecorder.stop(false);
    setLanguage(code);
    call(async () => {
      await client().confirmLanguage(code);
      return client().view();
    }, restore);
  }

  async function stop() {
    run.current += 1;
    const mine = run.current;
    recorder.stop(false);
    languageRecorder.stop(false);
    setClip(null);
    setTyping(null);
    setPending(null);
    setBusy(false);
    setFailure(null);
    setNotice(null);
    setScreen("stopped");
    setStopStatus("pending");
    try {
      await client().stop();
      if (mine === run.current) {
        setStopStatus("saved");
        forgetSession();
      }
    } catch {
      if (mine === run.current) setStopStatus("failed");
    }
  }

  function restart() {
    run.current += 1;
    languageRecorder.stop(false);
    api.current = null;
    setPromptId("");
    forgetSession();
    setLanguage("en");
    setClip(null);
    setFailure(null);
    setScreen("consent");
    setMet(false);
    setReviewOpen(false);
    setReview(null);
    setSuggestion(null);
    setLanguageHint(null);
    setQuestion(null);
    setPending(null);
    setPain(emptyPain);
    setRespondent(null);
    setProgress(null);
    setTyping(null);
    setFollowUp(null);
    setNotice(null);
    setResumeFailed(false);
    setStopStatus("idle");
  }

  function mascotState(): UiState {
    if (failure) return "error";
    if (currentRecorder.status === "recording") return "listening";
    if (screen === "language" && languageRecorder.checking) return "detecting";
    if (playbackState === "playing") return "speaking";
    if (busy) return screen === "language" ? "detecting" : "processing";
    if (playbackState === "failed") return "error";
    if (screen === "done") return "complete";
    if (screen === "confirm") {
      return typing === null ? "awaiting_answer_confirmation" : "manual_input";
    }
    if (screen === "language" && suggestion) return "confirming";
    if (currentRecorder.error || followUp === "retry") return "retry";
    if (followUp === "clarify") return "clarifying";
    return "idle";
  }

  const words = audioCopy(language);
  const intake = intakeCopy(language);
  const shell = shellCopy(language);
  const painQuestion = screen === "question" && question?.type === "pain_map";
  const shown = painQuestion
    ? "pain"
    : screen === "respondent" && !met
      ? "meet"
      : screen === "language" && suggestion
        ? "detected"
        : screen;
  const recorderMessage =
    currentRecorder.error === "short"
      ? screen === "language"
        ? "Try a short phrase again, or choose your language below."
        : copy.tooShort
      : currentRecorder.error && words[currentRecorder.error];
  const active = screen !== "done" && screen !== "stopped";
  const state = mascotState();
  useEffect(() => {
    debugEvent("ui", {
      screen,
      state,
      language,
      busy,
      mode: MOCK ? "mock" : DEMO ? "demo" : "real-ai",
      question_revision: question?.revision,
      pending_revision: pending?.revision,
      answered: progress?.answered,
      total: progress?.total,
    });
  }, [
    screen,
    state,
    language,
    busy,
    question?.revision,
    pending?.revision,
    progress?.answered,
    progress?.total,
  ]);

  function openSummary() {
    recorder.stop(false);
    languageRecorder.stop(false);
    setReview(null);
    setSummaryOpen(true);
    void call(() => client().review(), setReview);
  }

  function openReview() {
    recorder.stop(false);
    languageRecorder.stop(false);
    setReview(null);
    setReviewOpen(true);
    void call(() => client().review(), setReview);
  }

  const talk = (
    <TalkButton
      status={currentRecorder.status}
      language={screen === "language" ? "en" : language}
      label={screen === "language" ? "Tap & speak to auto-detect" : undefined}
      disabled={
        busy ||
        (screen === "language" &&
          languageRecorder.checking &&
          languageRecorder.status === "idle")
      }
      onStart={() => {
        voiceControls.current?.unlock();
        voiceControls.current?.stop();
        setFailure(null);
        if (screen === "language") {
          setSuggestion(null);
          setLanguageHint(null);
        }
        currentRecorder.start();
      }}
      onStop={() => currentRecorder.stop()}
    />
  );
  return (
    <>
      <div className="voice-shell" hidden={reviewOpen || summaryOpen}>
        <header className="voice-header">
          <div className="voice-header-inner">
            <div className="voice-brand">
              <span aria-hidden="true" className="voice-brand-mark" />
              <span>Lantern</span>
            </div>
            {active && (
              <div className="voice-links">
                {(screen === "respondent" ||
                  screen === "question" ||
                  screen === "confirm") && (
                  <button
                    type="button"
                    className="voice-link"
                    aria-label={copy.changeLanguage}
                    disabled={busy}
                    onClick={() => {
                      recorder.stop(false);
                      setPromptId("");
                      setSuggestion(null);
                      setLanguageHint(null);
                      setScreen("language");
                    }}
                  >
                    {nameOf(language)}
                  </button>
                )}
                <button
                  type="button"
                  className="voice-link"
                  onClick={() => setGuideOpen(true)}
                >
                  {shell.ask}
                </button>
                {screen !== "consent" && (
                  <button
                    type="button"
                    className="voice-link voice-stop"
                    onClick={stop}
                  >
                    {copy.stop}
                  </button>
                )}
              </div>
            )}
          </div>
        </header>

        <main
          className={`screen voice-screen${painQuestion ? " intake-wide" : ""}`}
          data-screen={shown}
          lang={
            screen === "consent" ||
            screen === "onboarding" ||
            screen === "language"
              ? "en"
              : language
          }
        >
          <div ref={orb} className="voice-stage" data-state={state}>
            <Mascot state={state} forceStatic />
            <p role="status" aria-atomic="true" className="voice-status">
              <span className="voice-state-dot" aria-hidden="true" />
              {playbackState === "loading"
                ? voice.loading
                : copy.status[state] || notice?.text || voice.ready}
            </p>
          </div>
          {(DEMO || MOCK) && <p className="voice-caption">{copy.demo}</p>}
          <PromptPlayer
            ref={voiceControls}
            promptId={promptId}
            load={loadPrompt}
            language={promptLanguage}
            show={
              !reviewOpen &&
              !summaryOpen &&
              screen !== "consent" &&
              screen !== "stopped"
            }
            disabled={
              busy || currentRecorder.status !== "idle" || typing !== null
            }
            onState={setPlaybackState}
            onLevel={setLevel}
          />
          {active && (failure || recorderMessage) && (
            <p role="alert" className="voice-alert">
              {recorderMessage || failure}
            </p>
          )}

          {screen === "consent" && (
            <>
              <p className="landing-urgent" role="note">
                <b>Urgent care comes first</b>
                This prototype does not diagnose, treat, or call an ambulance.
                For a medical emergency in Singapore, call 995.
              </p>
              <section className="landing-card">
                <p className="summary-tags">
                  <span>PRE-ARRIVAL INTAKE PROTOTYPE · 7 LANGUAGES</span>
                </p>
                <h1 tabIndex={-1} className="voice-heading landing-title">
                  Tell paramedics what happened, in your own language.
                </h1>
                <p className="voice-caption">
                  Answer a few questions while you wait for the ambulance. Then
                  show the crew a summary in English.
                </p>
                <div className="landing-before">
                  <b>Before you begin</b>
                  <ul className="voice-consent">
                    <li>
                      This collects your answers for a paramedic. It does not
                      diagnose or treat.
                    </li>
                    <li>
                      If you need urgent help, tell a person now. Do not wait
                      for this app.
                    </li>
                    <li>You can skip any question or stop at any time.</li>
                    <li>This is a prototype. Use made-up details only.</li>
                    <li>
                      If you don&apos;t know an answer, choose &ldquo;Not
                      Sure&rdquo; where available.
                    </li>
                    <li>
                      {MOCK
                        ? "Browser mock: your audio stays in this tab and answers are simulated."
                        : DEMO
                          ? "Backend demo: recordings are sent to the application backend; answers are simulated. Session data may be stored."
                          : "Recordings are sent to the application backend and the team's speech services. Confirmed answers are stored for review."}
                    </li>
                  </ul>
                </div>
                <button
                  type="button"
                  className="btn btn-action landing-begin"
                  disabled={busy || resumeFailed}
                  onClick={() => {
                    voiceControls.current?.unlock();
                    void call(
                      () => client().createSession(true),
                      (reply) => {
                        if (reply) showPrompt(reply);
                        setScreen("onboarding");
                      },
                    );
                  }}
                >
                  I agree, start →
                </button>
                {resumeFailed && (
                  <>
                    <button
                      className="btn btn-action"
                      disabled={busy}
                      onClick={() => void resume()}
                    >
                      Retry previous interview
                    </button>
                    <button
                      className="btn btn-quiet"
                      disabled={busy}
                      onClick={restart}
                    >
                      Forget this session and start again
                    </button>
                  </>
                )}
              </section>
              <div className="landing-steps" lang="en">
                {[
                  [
                    "1. Choose how to start",
                    "Tap a language or speak to let Lantern detect it.",
                  ],
                  [
                    "2. Answer what you know",
                    "Tell us what happened and share any known conditions, medicines, or allergies.",
                  ],
                  [
                    "3. Show the English summary",
                    "Share the summary and any reported high risk items with the ambulance crew.",
                  ],
                ].map(([title, body]) => (
                  <div key={title} className="summary-card">
                    <b>{title}</b>
                    <p className="text-muted">{body}</p>
                  </div>
                ))}
              </div>
            </>
          )}

          {screen === "onboarding" && (
            <Onboarding onDone={() => setScreen("language")} />
          )}

          {screen === "language" && suggestion && (
            <section className="detected" lang="en">
              <h1 tabIndex={-1} className="voice-heading">
                Language detected
              </h1>
              <div className="voice-card detected-card">
                <span className="voice-card-icon" aria-hidden="true">
                  <svg
                    width="24"
                    height="24"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                    strokeLinecap="round"
                  >
                    <path d="M5 10v4m4-8v12m4-9v6m4-8v10" />
                  </svg>
                </span>
                <span>
                  <b lang={suggestion}>
                    {nameOf(suggestion)} ({ENGLISH_NAME[suggestion]})
                  </b>
                  <small>
                    {DEMO || MOCK
                      ? "Demo detection"
                      : "Detected from your voice"}
                  </small>
                </span>
              </div>
              <button
                type="button"
                className="btn btn-action"
                disabled={busy}
                onClick={() => chooseLanguage(suggestion)}
              >
                Confirm &amp; continue
              </button>
              <button
                type="button"
                className="btn btn-soft"
                disabled={busy}
                onClick={() => setSuggestion(null)}
              >
                Choose another language
              </button>
            </section>
          )}

          {screen === "language" && !suggestion && (
            <>
              <h1 tabIndex={-1} className="voice-heading">
                Select your language
              </h1>
              {languageHint && (
                <p role="status" className="text-amber">
                  {languageHint}
                </p>
              )}
              {languageRecorder.hint && (
                <p role="status" className="text-amber">
                  {languageRecorder.hint}
                </p>
              )}
              <div className="grid grid-cols-2 gap-3">
                {LANGUAGES.map((item) => (
                  <button
                    key={item.code}
                    type="button"
                    lang={item.code}
                    className="voice-card"
                    disabled={busy}
                    onClick={() => chooseLanguage(item.code)}
                  >
                    <b>{item.name}</b>
                    <small lang="en">{ENGLISH_NAME[item.code]}</small>
                  </button>
                ))}
              </div>
              {DEMO || MOCK ? (
                <p className="text-muted">
                  Tap your language above. This demo does not analyze speech.
                </p>
              ) : (
                <>
                  {talk}
                  <p className="text-muted text-sm">
                    Tap the microphone, then say a short phrase when you see
                    Listening. Tap again when you finish, or choose your
                    language.
                  </p>
                  <p className="text-muted text-sm">
                    Chinese example: <span lang="zh">我想用中文回答问题。</span>
                  </p>
                </>
              )}
            </>
          )}

          {screen === "respondent" && !met && (
            <MeetLantern
              language={language}
              languageName={nameOf(language) ?? "English"}
              onContinue={() => setMet(true)}
              onChangeLanguage={() => {
                setPromptId("");
                setSuggestion(null);
                setLanguageHint(null);
                setScreen("language");
              }}
            />
          )}

          {screen === "respondent" && met && (
            <section className="intake-form" lang={language}>
              <h1 tabIndex={-1} className="voice-heading">
                {intake.who}
              </h1>
              <button
                type="button"
                className="voice-card"
                disabled={busy}
                onClick={() =>
                  void call(() => client().selectRespondent("patient"), restore)
                }
              >
                <span className="voice-card-icon">{personIcon(false)}</span>
                <b>{intake.patient}</b>
              </button>
              <button
                type="button"
                className="voice-card"
                aria-describedby="relay-hint"
                disabled={busy}
                onClick={() =>
                  void call(() => client().selectRespondent("helper"), restore)
                }
              >
                <span className="voice-card-icon">{personIcon(true)}</span>
                <b>{intake.helper}</b>
              </button>
              <p id="relay-hint" className="voice-note leading-relaxed">
                {intake.relay}
              </p>
            </section>
          )}

          {screen === "question" && question && (
            <>
              {progress && (
                <>
                  <div className="voice-steps" aria-hidden="true">
                    {Array.from({ length: progress.total }, (_, i) => (
                      <span key={i} data-done={i <= progress.answered} />
                    ))}
                    <em>
                      {progress.answered + 1}/{progress.total}
                    </em>
                  </div>
                  {language === "en" && EYEBROW[question.id] && (
                    <p className="voice-eyebrow">{EYEBROW[question.id]}</p>
                  )}
                  <p className="voice-progress">
                    {copy.questionOf(progress.answered + 1, progress.total)}
                  </p>
                </>
              )}
              {language !== "en" && promptLanguage !== language && (
                <p className="voice-caption">
                  {copy.noWording(nameOf(language) ?? language)}
                </p>
              )}
              {note && <p className="voice-caption">{note}</p>}
              <h1 tabIndex={-1} lang={promptLanguage} className="voice-heading">
                {prompt}
              </h1>
              {question.type === "pain_map" ? (
                <PainForm
                  language={language}
                  entry={pain}
                  onChange={setPain}
                  busy={busy}
                  onSubmit={() =>
                    void call(
                      () => client().submitPain(question.revision, pain),
                      apply,
                    )
                  }
                  onSkip={() => decideQuestion("skip")}
                />
              ) : isHistoryQuestion(question.id) &&
                detailFor !== question.id ? (
                <HistoryChoice
                  language={language}
                  questionId={question.id}
                  disabled={busy}
                  onYes={() => setDetailFor(question.id)}
                  onPick={decideQuestion}
                />
              ) : (
                <div className="voice-response">
                  {talk}
                  {(DEMO || MOCK) && question.id === "medications" && (
                    <button
                      type="button"
                      className="voice-link"
                      onClick={() => setPhotoOpen(true)}
                    >
                      Add a photo of the medicine (sample)
                    </button>
                  )}
                  {MOCK && (
                    <button
                      type="button"
                      className="voice-link"
                      disabled={busy || playing || recorder.status !== "idle"}
                      onClick={() =>
                        void call(
                          () =>
                            client().answer(
                              question.id,
                              new Blob(["fictional answer"]),
                            ),
                          apply,
                        )
                      }
                    >
                      Try a fictional answer
                    </button>
                  )}
                  {question.id === "onset" && language === "en" && (
                    <div className="voice-chips" lang="en">
                      {ONSET_CHIPS.map(([label, text]) => (
                        <button
                          key={label}
                          type="button"
                          className="voice-chip"
                          disabled={busy || recorder.status !== "idle"}
                          onClick={() => {
                            voiceControls.current?.stop();
                            void call(
                              () =>
                                client().answerText(
                                  question.id,
                                  question.revision,
                                  text,
                                ),
                              apply,
                            );
                          }}
                        >
                          {label}
                        </button>
                      ))}
                    </div>
                  )}
                  {question.id === "onset" && language === "en" && (
                    <OnsetInputs
                      disabled={busy || recorder.status !== "idle"}
                      onSend={(text) => {
                        voiceControls.current?.stop();
                        void call(
                          () =>
                            client().answerText(
                              question.id,
                              question.revision,
                              text,
                            ),
                          apply,
                        );
                      }}
                    />
                  )}
                  <TypedAnswer
                    key={`${question.id}:${question.revision}`}
                    language={language}
                    disabled={busy || recorder.status !== "idle"}
                    onSubmit={(text) => {
                      voiceControls.current?.stop();
                      void call(
                        () =>
                          client().answerText(
                            question.id,
                            question.revision,
                            text,
                          ),
                        apply,
                      );
                    }}
                  />
                  <SmallButtons<QuestionAction>
                    items={[
                      ["unresolved", copy.notSure],
                      ["skip", copy.skip],
                      ["decline", copy.decline],
                    ]}
                    disabled={busy || recorder.status !== "idle"}
                    onPick={decideQuestion}
                  />
                </div>
              )}
            </>
          )}

          {screen === "confirm" && pending && (
            <>
              <section className="voice-dialogue">
                <p className="voice-caption text-amber">{copy.notSaved}</p>
                <h1
                  tabIndex={-1}
                  lang={promptLanguage}
                  className="voice-heading"
                >
                  {pending.confirmation_text}
                </h1>
                {pending.pain_entry ? (
                  <PainSelection
                    entry={pending.pain_entry}
                    language={language}
                  />
                ) : (
                  pending.native_transcript && (
                    <p lang={language} className="text-muted mt-3 break-words">
                      {copy.heard} {pending.native_transcript}
                    </p>
                  )
                )}
                {respondent === "helper" && (
                  <p lang={language} className="mt-3 text-muted">
                    {intake.relay}
                  </p>
                )}
                {!pending.pain_entry && DEMO && clip && !playing && (
                  <ClipCheck audio={clip} />
                )}
              </section>
              {promptLanguage !== language && (
                <p role="status" className="text-amber">
                  {copy.untranslated}
                </p>
              )}
              {typing === null ? (
                <>
                  <button
                    type="button"
                    className="btn btn-action"
                    disabled={busy}
                    onClick={() => decide("confirm")}
                  >
                    {pending.pain_entry ? intake.confirm : copy.confirm}
                  </button>
                  <div className="voice-links">
                    <button
                      type="button"
                      className="voice-link"
                      disabled={busy}
                      onClick={() => decide("reject")}
                    >
                      {pending.pain_entry ? intake.edit : copy.sayAgain}
                    </button>
                    {!pending.pain_entry && (
                      <button
                        type="button"
                        className="voice-link"
                        disabled={busy}
                        onClick={() => setTyping("")}
                      >
                        {copy.type}
                      </button>
                    )}
                  </div>
                  <SmallButtons<PendingAction>
                    items={[
                      ["unsure", copy.notSure],
                      ["skip", copy.skip],
                      ["decline", copy.decline],
                    ]}
                    disabled={busy}
                    onPick={decide}
                  />
                  <button
                    type="button"
                    className="voice-link self-center"
                    disabled={busy}
                    onClick={() => decide("unresolved")}
                  >
                    {copy.askParamedic}
                  </button>
                </>
              ) : (
                <form
                  className="flex flex-col gap-3"
                  onSubmit={(event) => {
                    event.preventDefault();
                    call(
                      () =>
                        client().correct(
                          pending.id,
                          pending.revision,
                          typing.trim(),
                        ),
                      apply,
                    );
                  }}
                >
                  <label htmlFor="correction" className="font-semibold">
                    {copy.typeLabel}
                  </label>
                  <textarea
                    id="correction"
                    className="voice-textarea"
                    maxLength={4000}
                    value={typing}
                    autoFocus
                    onChange={(event) => setTyping(event.target.value)}
                  />
                  <button
                    type="submit"
                    className="btn btn-action"
                    disabled={busy || !typing.trim()}
                  >
                    {copy.checkTyped}
                  </button>
                  <button
                    type="button"
                    className="btn btn-quiet"
                    onClick={() => setTyping(null)}
                  >
                    {copy.cancel}
                  </button>
                </form>
              )}
            </>
          )}

          {!active && (
            <>
              <h1 tabIndex={-1} className="voice-heading">
                {screen === "done" ? copy.doneTitle : copy.stoppedTitle}
              </h1>
              <p className="voice-caption">
                {screen === "done" ? copy.doneBody : copy.stoppedBody}
              </p>
              {screen === "stopped" && (
                <p role={stopStatus === "failed" ? "alert" : "status"}>
                  {stopStatus === "pending"
                    ? copy.stopPending
                    : stopStatus === "saved"
                      ? copy.stopSaved
                      : copy.stopFailed}
                </p>
              )}
              {screen === "stopped" && stopStatus === "failed" && (
                <button className="btn btn-action" onClick={() => void stop()}>
                  {copy.retryStop}
                </button>
              )}
              <button
                type="button"
                className="btn btn-danger"
                disabled={busy || stopStatus === "pending"}
                onClick={openSummary}
              >
                {shell.generate}
              </button>
              <button
                type="button"
                className="btn btn-quiet"
                disabled={busy || stopStatus === "pending"}
                onClick={openReview}
              >
                {copy.review}
              </button>
              <button
                type="button"
                className="btn btn-quiet mt-auto"
                onClick={restart}
              >
                {copy.restart}
              </button>
            </>
          )}
          {active && screen !== "consent" && screen !== "onboarding" && (
            <ConversationHistory
              key={`${progress?.answered ?? 0}:${language}:${screen}`}
              language={language}
              load={() => client().review()}
              disabled={
                busy ||
                playing ||
                currentRecorder.status !== "idle" ||
                languageRecorder.checking
              }
              onReview={openReview}
            />
          )}
        </main>
      </div>
      {photoOpen && <SampleAttachment onClose={() => setPhotoOpen(false)} />}
      {guideOpen && (
        <IntakeGuide screen={screen} onClose={() => setGuideOpen(false)} />
      )}
      {summaryOpen && (
        <ParamedicSummary
          review={review}
          api={client}
          onBack={() => setSummaryOpen(false)}
        />
      )}
      {reviewOpen && (
        <ReviewForm
          review={review}
          busy={busy}
          error={failure}
          onBack={() => {
            setReviewOpen(false);
            setFailure(null);
          }}
          onRetry={openReview}
        />
      )}
    </>
  );
}
