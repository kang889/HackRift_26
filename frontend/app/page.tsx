"use client";

import { useState } from "react";

type Screen = "welcome" | "language" | "interview" | "complete";

const languages = [
  { code: "en", label: "English" },
  { code: "zh", label: "中文" },
  { code: "ms", label: "Bahasa Melayu" },
  { code: "ta", label: "தமிழ்" },
];

export default function Home() {
  const [screen, setScreen] = useState<Screen>("welcome");
  const [language, setLanguage] = useState("");
  const [isRecording, setIsRecording] = useState(false);

  function chooseLanguage(selectedLanguage: string) {
    setLanguage(selectedLanguage);
    setScreen("interview");
  }

  function startAgain() {
    setLanguage("");
    setIsRecording(false);
    setScreen("welcome");
  }

  return (
    <main className="min-h-screen bg-slate-50 px-5 py-8 text-slate-900 sm:px-8">
      <section className="mx-auto flex min-h-[calc(100vh-4rem)] w-full max-w-xl flex-col rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 sm:p-10">
        <header className="mb-10 flex items-center gap-3">
          <div
            aria-hidden="true"
            className="flex size-11 items-center justify-center rounded-full bg-teal-100 text-xl"
          >
            +
          </div>
          <div>
            <p className="text-sm font-semibold text-teal-700">CareConnect</p>
            <p className="text-xs text-slate-500">Voice history assistant</p>
          </div>
        </header>

        {screen === "welcome" && (
          <div className="my-auto space-y-6">
            <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal-700">
              Welcome
            </p>
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
              Let&apos;s collect your medical history.
            </h1>
            <p className="text-lg leading-8 text-slate-600">
              Your responses will help a paramedic understand your situation.
              This tool does not give medical advice or emergency treatment.
            </p>
            <button
              className="w-full rounded-xl bg-teal-700 px-5 py-4 font-semibold text-white transition hover:bg-teal-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
              onClick={() => setScreen("language")}
            >
              I understand — continue
            </button>
          </div>
        )}

        {screen === "language" && (
          <div className="my-auto space-y-6">
            <div>
              <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal-700">
                Step 1 of 2
              </p>
              <h1 className="mt-2 text-3xl font-bold tracking-tight">
                Choose your language
              </h1>
              <p className="mt-3 text-slate-600">
                You can change this later if the selection is incorrect.
              </p>
            </div>
            <div className="grid gap-3">
              {languages.map((item) => (
                <button
                  className="rounded-xl border border-slate-300 px-5 py-4 text-left text-lg font-semibold transition hover:border-teal-700 hover:bg-teal-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
                  key={item.code}
                  onClick={() => chooseLanguage(item.label)}
                >
                  {item.label}
                </button>
              ))}
            </div>
            <button
              className="text-left font-semibold text-teal-700 underline underline-offset-4"
              onClick={() => setScreen("welcome")}
            >
              Back
            </button>
          </div>
        )}

        {screen === "interview" && (
          <div className="my-auto space-y-7">
            <div className="flex items-center justify-between gap-4 text-sm">
              <span className="font-semibold text-teal-700">{language}</span>
              <span className="text-slate-500">Question 1 of 5</span>
            </div>
            <div
              aria-label="Interview progress: question 1 of 5"
              className="h-2 overflow-hidden rounded-full bg-slate-200"
              role="progressbar"
              aria-valuemax={5}
              aria-valuemin={1}
              aria-valuenow={1}
            >
              <div className="h-full w-1/5 rounded-full bg-teal-700" />
            </div>
            <div className="space-y-3">
              <p className="text-sm font-semibold uppercase tracking-[0.16em] text-teal-700">
                Main concern
              </p>
              <h1 className="text-3xl font-bold tracking-tight">
                What is bothering you the most?
              </h1>
              <p className="leading-7 text-slate-600">
                Press the button, speak clearly, then stop the recording when
                you are finished.
              </p>
            </div>
            <button
              aria-pressed={isRecording}
              className={`w-full rounded-xl px-5 py-4 font-semibold text-white transition focus-visible:outline-2 focus-visible:outline-offset-2 ${isRecording ? "bg-red-700 hover:bg-red-800 focus-visible:outline-red-700" : "bg-teal-700 hover:bg-teal-800 focus-visible:outline-teal-700"}`}
              onClick={() => setIsRecording((recording) => !recording)}
            >
              {isRecording ? "Stop recording" : "Start recording"}
            </button>
            <button
              className="w-full rounded-xl border border-slate-300 px-5 py-4 font-semibold text-slate-700 transition hover:bg-slate-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
              onClick={() => setScreen("complete")}
            >
              Use mock answer
            </button>
            <button
              className="w-full text-center font-semibold text-teal-700 underline underline-offset-4"
              onClick={startAgain}
            >
              Stop and seek human help
            </button>
          </div>
        )}

        {screen === "complete" && (
          <div className="my-auto space-y-6 text-center">
            <div
              aria-hidden="true"
              className="mx-auto flex size-16 items-center justify-center rounded-full bg-teal-100 text-3xl text-teal-800"
            >
              ✓
            </div>
            <h1 className="text-3xl font-bold tracking-tight">Thank you</h1>
            <p className="text-lg leading-8 text-slate-600">
              Your responses have been recorded for the paramedic to review.
            </p>
            <button
              className="w-full rounded-xl bg-teal-700 px-5 py-4 font-semibold text-white transition hover:bg-teal-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700"
              onClick={startAgain}
            >
              Start another interview
            </button>
          </div>
        )}
      </section>
    </main>
  );
}
