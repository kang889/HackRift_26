"use client";

import { useEffect, useRef, useState } from "react";
import { audioCopy } from "@/lib/audio-copy";
import { debugEvent } from "@/lib/debug";
import { createHttpApi, forgetSession, hasSavedSession } from "@/lib/http";
import { intakeCopy } from "@/lib/intake-copy";
import { languageFeedback } from "@/lib/language-feedback";
import { createMockApi } from "@/lib/mock";
import { createPromptAudioCache } from "@/lib/prompt-audio";
import type { SessionReview } from "@/lib/review";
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
import { HoldToTalk } from "./HoldToTalk";
import { Mascot } from "./mascot/Mascot";
import { emptyPain, PainForm, PainSelection } from "./PainForm";
import { PromptPlayer } from "./PromptPlayer";
import { ReviewForm } from "./ReviewForm";

type Screen =
  | "consent"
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

const STATUS: Record<UiState, string> = {
  idle: "",
  detecting: "Detecting your language…",
  confirming: "Is this your language?",
  speaking: "Speaking",
  listening: "Listening",
  processing: "Working…",
  clarifying: "One more detail, please",
  retry: "Let’s try again",
  complete: "Finished",
  error: "Something went wrong",
  awaiting_answer_confirmation: "Waiting for you to check",
  correcting: "Correcting",
  manual_input: "Type your answer",
};

function explain(status: number) {
  if (status === 429) return "The system is busy. Wait a moment and try again.";
  if (status === 503 || status === 0) {
    return "The service cannot be reached. You can try again, or ask a person for help.";
  }
  if (status === 409)
    return "That screen was out of date. It has been refreshed.";
  if (status === 422) return "That could not be used. Say it again or type it.";
  if (status === 413)
    return "That recording was too large. Please record a shorter answer.";
  return "Something went wrong. Please try again or ask a person for help.";
}

const nameOf = (code: Language) =>
  LANGUAGES.find((item) => item.code === code)?.name;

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
    <div className="grid grid-cols-3 gap-2">
      {items.map(([action, label]) => (
        <button
          key={action}
          type="button"
          className="btn btn-quiet text-base"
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
  const [playing, setPlaying] = useState(false);
  const [followUp, setFollowUp] = useState<"clarify" | "retry" | null>(null);
  const [pending, setPending] = useState<PendingAnswer | null>(null);
  const [pain, setPain] = useState<PainEntry>(emptyPain);
  const [respondent, setRespondent] = useState<SessionView["respondent"]>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [typing, setTyping] = useState<string | null>(null);
  const [notice, setNotice] = useState<Notice>(null);
  // Demo-only playback so you can check what the microphone captured.
  const [clip, setClip] = useState<Blob | null>(null);
  const [resumeFailed, setResumeFailed] = useState(false);
  const [stopStatus, setStopStatus] = useState<
    "idle" | "pending" | "saved" | "failed"
  >("idle");

  const client = () =>
    (api.current ??= MOCK ? createMockApi() : createHttpApi());
  const [promptAudio] = useState(() =>
    createPromptAudioCache((id) => client().promptAudio(id)),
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
      setFailure(explain(status));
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
    if (view.status === "complete") setScreen("done");
    else if (view.status === "stopped") setScreen("stopped");
    else if (view.needs_respondent) setScreen("respondent");
    else if (!view.question) setScreen("language");
    else {
      showQuestion(view.question);
      if (view.reply) showPrompt(view.reply);
      if (view.pending_answer) setScreen("confirm");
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
        setFailure(
          "Your previous session is no longer available. Start a new interview.",
        );
      } else {
        setResumeFailed(true);
        setFailure(
          "Your previous interview could not be loaded. Retry when connected.",
        );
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
    document.querySelector<HTMLElement>("main h1")?.focus();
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
  });
  const languageRecorder = useLanguageRecorder(
    (audio) => client().detectLanguage(audio),
    (result) => {
      const feedback = languageFeedback(result);
      setSuggestion(feedback.suggestion);
      setLanguageHint(feedback.message);
    },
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
          setNotice({ tone: "saved", text: "✓ Saved: your last answer" });
        } else if (action !== "reject") {
          setNotice({ tone: "open", text: "Marked for the paramedic" });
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
        setNotice({ tone: "open", text: "Marked for the paramedic" });
      },
    );
  }

  function chooseLanguage(code: Language) {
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
    forgetSession();
    setLanguage("en");
    setClip(null);
    setFailure(null);
    setScreen("consent");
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
    if (screen === "done") return "complete";
    if (failure) return "error";
    if (currentRecorder.status === "recording") return "listening";
    if (screen === "language" && languageRecorder.checking) return "detecting";
    if (playing) return "speaking";
    if (busy) return screen === "language" ? "detecting" : "processing";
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
  const painQuestion = screen === "question" && question?.type === "pain_map";
  const recorderMessage =
    currentRecorder.error === "short"
      ? screen === "language"
        ? "Not enough clear speech yet. Hold the button and say a short phrase, or tap your language."
        : "That was too short. Hold the button while you speak."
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

  function openReview() {
    recorder.stop(false);
    languageRecorder.stop(false);
    setReview(null);
    setReviewOpen(true);
    void call(() => client().review(), setReview);
  }

  if (reviewOpen)
    return (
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
    );

  const talk = (
    <HoldToTalk
      status={currentRecorder.status}
      disabled={
        busy ||
        playing ||
        (screen === "language" &&
          languageRecorder.checking &&
          languageRecorder.status === "idle")
      }
      onStart={() => {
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
      <header className="bg-navy/95 sticky top-0 z-10">
        <div className="mx-auto flex max-w-md items-center justify-between px-4 py-3">
          <div>
            <p className="font-bold">Lantern</p>
            {DEMO && (
              <p className="text-muted text-sm">Demo: answers are simulated</p>
            )}
          </div>
          {active && (
            <div className="flex gap-2">
              {(screen === "respondent" ||
                screen === "question" ||
                screen === "confirm") && (
                <button
                  type="button"
                  className="btn-quiet min-h-12 rounded-xl px-3 font-semibold"
                  aria-label="Change language"
                  disabled={busy}
                  onClick={() => {
                    recorder.stop(false);
                    setSuggestion(null);
                    setLanguageHint(null);
                    setScreen("language");
                  }}
                >
                  {nameOf(language)}
                </button>
              )}
              <button type="button" className="btn-stop" onClick={stop}>
                Stop
              </button>
            </div>
          )}
        </div>
      </header>

      <main
        className={`screen${painQuestion ? " intake-wide" : ""}`}
        data-screen={painQuestion ? "pain" : screen}
      >
        {active && screen !== "consent" && (
          <button
            type="button"
            disabled={
              busy ||
              playing ||
              currentRecorder.status !== "idle" ||
              languageRecorder.checking
            }
            onClick={openReview}
            className="btn-quiet min-h-14 self-end rounded-2xl px-4 text-sm font-semibold disabled:opacity-50"
          >
            Review recorded answers ↗
          </button>
        )}
        <Mascot state={state} />
        <p role="status" className="text-muted min-h-6 text-center">
          {STATUS[state]}
        </p>
        {notice && (
          <p
            role="status"
            className={`rounded-xl border-2 px-4 py-2 text-center font-semibold ${
              notice.tone === "saved"
                ? "border-green text-green"
                : "border-amber text-amber"
            }`}
          >
            {notice.text}
          </p>
        )}
        {active && (failure || recorderMessage) && (
          <p
            role="alert"
            className="border-amber rounded-xl border-2 px-4 py-3"
          >
            {recorderMessage || failure}
          </p>
        )}

        {screen === "consent" && (
          <>
            <h1 tabIndex={-1} className="text-3xl font-bold">
              Before we start
            </h1>
            <ul className="list-disc space-y-2 pl-6 text-lg">
              <li>
                This collects your answers for a paramedic. It does not diagnose
                or treat.
              </li>
              <li>
                If you need urgent help, tell a person now. Do not wait for this
                app.
              </li>
              <li>You can skip any question or stop at any time.</li>
              <li>This is a prototype. Use made-up details only.</li>
              <li>
                {MOCK
                  ? "Browser mock: your audio stays in this tab and answers are simulated."
                  : DEMO
                    ? "Backend demo: recordings are sent to the application backend; answers are simulated. Session data may be stored."
                    : "Recordings are sent to the application backend and the team's speech services. Confirmed answers are stored for review."}
              </li>
            </ul>
            <button
              type="button"
              className="btn btn-action mt-auto"
              disabled={busy || resumeFailed}
              onClick={() =>
                call(
                  () => client().createSession(true),
                  () => setScreen("language"),
                )
              }
            >
              I agree, start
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
          </>
        )}

        {screen === "language" && (
          <>
            <h1 tabIndex={-1} className="text-3xl font-bold">
              Choose your language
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
            {suggestion && (
              <button
                type="button"
                className="btn btn-action"
                disabled={busy}
                onClick={() => chooseLanguage(suggestion)}
              >
                Yes, use {nameOf(suggestion)}
              </button>
            )}
            {DEMO || MOCK ? (
              <p className="text-muted">
                Tap your language below. This demo does not analyze speech.
              </p>
            ) : (
              <>
                {talk}
                <p className="text-muted">
                  Say a short phrase once Listening appears. We try after about
                  1–2 seconds of speech; keep holding and speaking if unsure.
                  You can release whenever you finish, or tap your language
                  below.
                </p>
                <p className="text-muted">
                  Chinese example: <span lang="zh">我想用中文回答问题。</span>
                </p>
              </>
            )}
            <div className="grid grid-cols-2 gap-2">
              {LANGUAGES.map((item) => (
                <button
                  key={item.code}
                  type="button"
                  lang={item.code}
                  className="btn btn-quiet"
                  disabled={busy}
                  onClick={() => chooseLanguage(item.code)}
                >
                  {item.name}
                </button>
              ))}
            </div>
          </>
        )}

        {screen === "respondent" && (
          <section className="intake-form" lang={language}>
            <h1 tabIndex={-1} className="intake-heading">
              {intake.who}
            </h1>
            <button
              type="button"
              className="btn btn-action"
              disabled={busy}
              onClick={() =>
                void call(() => client().selectRespondent("patient"), restore)
              }
            >
              {intake.patient}
            </button>
            <button
              type="button"
              className="btn btn-quiet"
              aria-describedby="relay-hint"
              disabled={busy}
              onClick={() =>
                void call(() => client().selectRespondent("helper"), restore)
              }
            >
              {intake.helper}
            </button>
            <p id="relay-hint" className="text-muted leading-relaxed">
              {intake.relay}
            </p>
          </section>
        )}

        {screen === "question" && question && (
          <>
            {progress && (
              <p className="text-muted">
                Question {progress.answered + 1} of {progress.total}
              </p>
            )}
            {language !== "en" && (
              <p className="text-amber">
                {promptLanguage === language
                  ? `Draft ${nameOf(language)} wording, not yet reviewed.`
                  : `${nameOf(language)} wording is not available yet. Shown in English.`}
              </p>
            )}
            {note && <p className="text-lg">{note}</p>}
            <h1
              tabIndex={-1}
              lang={promptLanguage}
              className="text-3xl leading-snug font-bold"
            >
              {prompt}
            </h1>
            <PromptPlayer
              key={promptId + prompt}
              load={(signal) => promptAudio.get(promptId, signal)}
              language={language}
              disabled={busy || recorder.status !== "idle"}
              onPlaying={setPlaying}
            />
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
            ) : (
              <div className="mt-auto flex flex-col gap-3">
                {talk}
                <SmallButtons<QuestionAction>
                  items={[
                    ["unresolved", "Not sure"],
                    ["skip", "Skip"],
                    ["decline", "Decline"],
                  ]}
                  disabled={busy}
                  onPick={decideQuestion}
                />
              </div>
            )}
          </>
        )}

        {screen === "confirm" && pending && (
          <>
            <section className="border-amber bg-surface rounded-2xl border-2 p-4">
              <p className="text-amber font-bold">
                Not saved yet. Please check.
              </p>
              <h1
                tabIndex={-1}
                lang={promptLanguage}
                className="mt-2 text-2xl leading-snug font-bold break-words"
              >
                {pending.confirmation_text}
              </h1>
              {pending.pain_entry ? (
                <PainSelection entry={pending.pain_entry} language={language} />
              ) : (
                <p lang={language} className="text-muted mt-3 break-words">
                  What was heard: {pending.native_transcript}
                </p>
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
                This confirmation could not be translated. Shown in English;
                please ask for help if you cannot check it.
              </p>
            )}
            <PromptPlayer
              key={promptId + pending.id + pending.revision}
              load={(signal) => promptAudio.get(promptId, signal)}
              language={promptLanguage}
              label="▶ Play confirmation"
              disabled={busy || typing !== null}
              onPlaying={setPlaying}
            />

            {typing === null ? (
              <>
                <button
                  type="button"
                  className="btn btn-action"
                  disabled={busy}
                  onClick={() => decide("confirm")}
                >
                  {pending.pain_entry ? intake.confirm : "Confirm"}
                </button>
                <button
                  type="button"
                  className="btn btn-quiet"
                  disabled={busy}
                  onClick={() => decide("reject")}
                >
                  {pending.pain_entry ? intake.edit : "Say again"}
                </button>
                {!pending.pain_entry && (
                  <button
                    type="button"
                    className="btn btn-quiet"
                    disabled={busy}
                    onClick={() => setTyping("")}
                  >
                    Type
                  </button>
                )}
                <SmallButtons<PendingAction>
                  items={[
                    ["unsure", "Not sure"],
                    ["skip", "Skip"],
                    ["decline", "Decline"],
                  ]}
                  disabled={busy}
                  onPick={decide}
                />
                <button
                  type="button"
                  className="btn btn-quiet text-base"
                  disabled={busy}
                  onClick={() => decide("unresolved")}
                >
                  Ask a paramedic about this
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
                  Type your answer
                </label>
                <textarea
                  id="correction"
                  className="border-muted/50 bg-surface min-h-28 rounded-2xl border-2 p-3 text-lg"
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
                  Check my typed answer
                </button>
                <button
                  type="button"
                  className="btn btn-quiet"
                  onClick={() => setTyping(null)}
                >
                  Cancel
                </button>
              </form>
            )}
          </>
        )}

        {!active && (
          <>
            <h1 tabIndex={-1} className="text-3xl font-bold">
              {screen === "done" ? "All done" : "Stopped"}
            </h1>
            <p className="text-lg">
              {screen === "done"
                ? "Thank you. A paramedic still needs to check your answers."
                : "Recording has stopped on this device. Please tell a paramedic or another person that you stopped."}
            </p>
            {screen === "stopped" && (
              <p role={stopStatus === "failed" ? "alert" : "status"}>
                {stopStatus === "pending"
                  ? "Waiting for the server to acknowledge the stop…"
                  : stopStatus === "saved"
                    ? "The server acknowledged the stop."
                    : "The server has not acknowledged the stop. Its session may still be active; retry when connected."}
              </p>
            )}
            {screen === "stopped" && stopStatus === "failed" && (
              <button className="btn btn-action" onClick={() => void stop()}>
                Retry notifying server
              </button>
            )}
            <button
              type="button"
              className="btn btn-action"
              disabled={busy || stopStatus === "pending"}
              onClick={openReview}
            >
              Review recorded answers
            </button>
            <button
              type="button"
              className="btn btn-quiet mt-auto"
              onClick={restart}
            >
              Restart demo
            </button>
          </>
        )}
      </main>
    </>
  );
}
