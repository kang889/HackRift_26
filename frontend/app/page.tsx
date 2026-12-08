"use client";

import { useEffect, useRef, useState } from "react";
import Recorder from "./recorder";
import { buttonStyle } from "./button";
import { audioCopy } from "./audio-copy";
import {
  copy,
  languages,
  questions,
  type Language,
  type Screen,
} from "./interview-fixtures";

const button = buttonStyle + " w-full";
const primary = button + " bg-teal-700 text-white hover:bg-teal-800";

export default function Home() {
  const [screen, setScreen] = useState<Screen>("welcome");
  const [consent, setConsent] = useState(false);
  const [language, setLanguage] = useState<Language>("en");
  const [answered, setAnswered] = useState(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const text = copy[language];
  const question = questions[answered];
  const active = !["complete", "stopped"].includes(screen);

  useEffect(() => {
    heading.current?.focus();
  }, [screen, answered]);

  function navigate(next: Screen) {
    setScreen(next);
  }
  function restart() {
    setConsent(false);
    setLanguage("en");
    setAnswered(0);
    navigate("welcome");
  }
  function submitSample() {
    if (!question) return;
    setAnswered(answered + 1);
    if (answered + 1 === questions.length) navigate("complete");
  }

  const title =
    screen === "welcome"
      ? "Welcome to the voice interview demo"
      : screen === "language"
        ? "Choose your language"
        : screen === "confirming"
          ? text.confirm
          : screen === "interview"
            ? question.text[language]
            : screen === "complete"
              ? text.complete
              : screen === "stopped"
                ? text.stopped
                : text.error;

  return (
    <>
      <nav className="flex h-16 items-center border-b border-slate-200 bg-white px-6 sm:px-10">
        <div
          aria-label="Template logo"
          className="flex size-10 items-center justify-center rounded-xl border border-dashed border-emerald-900/30 text-xs font-semibold text-emerald-900"
        >
          Logo
        </div>
      </nav>
      <main className="min-h-[calc(100vh-4rem)] bg-background px-4 py-6 text-slate-900 sm:px-8">
        <section className="mx-auto w-full max-w-xl space-y-6 rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-10">
          <header className="space-y-2">
            <p className="font-semibold text-teal-800">
              Multilingual Paramedic Voice Interviewer
            </p>
            <p className="rounded-lg bg-amber-50 p-3 text-sm leading-6 text-amber-950">
              Demo only — use fictional answers. Optional microphone recordings
              stay temporarily in this tab and are never uploaded. Draft wording
              and translations require team review.
            </p>
          </header>
          <div
            lang={
              screen === "welcome" || screen === "language" ? "en" : language
            }
            className="space-y-6 break-words"
          >
            <h1
              ref={heading}
              tabIndex={-1}
              className="text-3xl font-bold leading-relaxed tracking-tight focus:outline-none"
            >
              {title}
            </h1>

            {screen === "welcome" && (
              <>
                <p className="leading-7">
                  Try a sample interview for collecting patient history. This
                  tool does not provide medical advice or emergency treatment.
                  Do not delay seeking human assistance.
                </p>
                <label className="flex min-h-12 cursor-pointer items-start gap-3 rounded-xl border border-slate-300 p-4">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(event) => setConsent(event.target.checked)}
                    className="mt-1 size-5 shrink-0 accent-teal-700"
                  />
                  <span>
                    I understand this is a demonstration and agree to continue
                    using fictional information. If I start recording, I agree
                    to temporary microphone capture for local playback.
                  </span>
                </label>
                <button
                  className={primary}
                  disabled={!consent}
                  onClick={() => navigate("language")}
                >
                  Continue
                </button>
              </>
            )}

            {screen === "language" && (
              <>
                <p>
                  Choose a language for the sample questions. You will confirm
                  it next.
                </p>
                <div className="grid gap-3">
                  {languages.map((item) => (
                    <button
                      key={item.code}
                      lang={item.code}
                      className={button}
                      onClick={() => {
                        setLanguage(item.code);
                        navigate("confirming");
                      }}
                    >
                      {item.label}
                    </button>
                  ))}
                </div>
                <button className={button} onClick={() => navigate("welcome")}>
                  Back to consent
                </button>
              </>
            )}

            {screen === "confirming" && (
              <>
                <button
                  className={primary}
                  onClick={() => navigate("interview")}
                >
                  {text.yes}
                </button>
                <button className={button} onClick={() => navigate("language")}>
                  {text.change}
                </button>
              </>
            )}

            {(screen === "interview" || screen === "complete") && (
              <div className="space-y-2">
                <p>
                  {text.progress}: {answered} / {questions.length}
                </p>
                <progress
                  aria-label={text.progress}
                  className="h-3 w-full accent-teal-700"
                  max={questions.length}
                  value={answered}
                />
              </div>
            )}

            {screen === "interview" && (
              <>
                <p className="text-sm text-slate-600">
                  {text.question} {answered + 1} / {questions.length}
                </p>
                <Recorder key={question.id + language} language={language} />
                <div className="space-y-2 rounded-xl bg-teal-50 p-4">
                  <p className="text-sm font-semibold text-teal-800">
                    {text.sample}
                  </p>
                  <p>{question.answer[language]}</p>
                </div>
                <button className={primary} onClick={submitSample}>
                  {text.next}
                </button>
                <button className={button} onClick={() => navigate("language")}>
                  {text.change}
                </button>
                <details className="rounded-xl border border-slate-200 p-4">
                  <summary className="cursor-pointer py-3 focus-visible:outline-2 focus-visible:outline-teal-700">
                    {audioCopy[language].demo}
                  </summary>
                  <button
                    className={button + " mt-3"}
                    onClick={() => navigate("error")}
                  >
                    {text.simulate}
                  </button>
                </details>
              </>
            )}

            {screen === "error" && (
              <>
                <p role="alert">{text.failed}</p>
                <button
                  className={primary}
                  onClick={() => navigate("interview")}
                >
                  {text.retry}
                </button>
                <button className={button} onClick={() => navigate("language")}>
                  {text.change}
                </button>
              </>
            )}
            {screen === "stopped" && <p>{text.help}</p>}
            {screen === "complete" && <p>{text.done}</p>}
            {!active && (
              <button className={primary} onClick={restart}>
                {text.restart}
              </button>
            )}
            {active && (
              <button
                className={button + " text-red-800"}
                onClick={() => navigate("stopped")}
              >
                {text.stop}
              </button>
            )}
          </div>
        </section>
      </main>
    </>
  );
}
