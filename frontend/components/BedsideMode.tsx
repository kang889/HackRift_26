"use client";

import { useRef, useState } from "react";
import type { Api } from "@/lib/types";

// The paramedic picks one of these English questions; the patient gets it in
// their language (machine translation, unreviewed) and taps an answer.
const QUESTIONS: [string, string][] = [
  ["chest_pain", "Are you having chest pain?"],
  ["breathing", "Is it hard to breathe?"],
  ["dizzy", "Do you feel dizzy?"],
  ["allergies", "Do you have any allergies?"],
  ["medicine", "Did you take any medicine today?"],
  ["move", "Can you move your arms and legs?"],
];

type Asked = Awaited<ReturnType<Api["bedside"]>> & { english: string };

export function BedsideMode({
  api,
  onClose,
}: {
  api: () => Api;
  onClose: () => void;
}) {
  const [asked, setAsked] = useState<Asked | null>(null);
  const [answer, setAnswer] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const player = useRef<HTMLAudioElement | null>(null);

  async function play(promptId: string) {
    setProblem(null);
    try {
      const blob = await api().promptAudio(promptId);
      player.current?.pause();
      const audio = new Audio(URL.createObjectURL(blob));
      player.current = audio;
      await audio.play();
    } catch {
      setProblem("Audio is unavailable. The patient can read the question.");
    }
  }

  async function ask(key: string, english: string) {
    setBusy(true);
    setAnswer(null);
    try {
      const result = await api().bedside(key);
      setAsked({ ...result, english });
      void play(result.reply.prompt_id);
    } catch {
      setProblem("Could not prepare that question. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div
      className="bedside"
      role="dialog"
      aria-modal="true"
      aria-label="Bedside mode"
    >
      <div className="bedside-top">
        <div className="bedside-bar">
          <p className="voice-eyebrow">Bedside mode / paramedic</p>
          <button type="button" className="bedside-close" onClick={onClose}>
            Close ×
          </button>
        </div>
        <h2>Ask a question</h2>
        <p>Select an English question for the patient.</p>
        <div className="bedside-grid" lang="en">
          {QUESTIONS.map(([key, text], index) => (
            <button
              key={key}
              type="button"
              disabled={busy}
              aria-pressed={asked?.english === text}
              onClick={() => void ask(key, text)}
            >
              <small>{String(index + 1).padStart(2, "0")}</small>
              {text}
            </button>
          ))}
        </div>
      </div>
      <div className="bedside-patient">
        {problem && (
          <p role="alert" className="voice-alert">
            {problem}
          </p>
        )}
        {asked ? (
          <>
            <div className="voice-links">
              <button
                type="button"
                className="voice-link"
                onClick={() => void play(asked.reply.prompt_id)}
              >
                Play again
              </button>
            </div>
            <h2 lang={asked.reply.language}>{asked.reply.text}</h2>
            {asked.machine_translated && (
              <p className="voice-caption">
                Machine translation, not clinically reviewed. English:{" "}
                {asked.english}
              </p>
            )}
            <div className="bedside-answers">
              {(
                [
                  ["yes", "yes"],
                  ["no", "no"],
                  ["not_sure", "unsure"],
                ] as const
              ).map(([key, tone]) => (
                <button
                  key={key}
                  type="button"
                  className="voice-status-card"
                  data-tone={
                    tone === "yes" ? "none" : tone === "no" ? "no" : "unsure"
                  }
                  aria-pressed={answer === key}
                  onClick={() => setAnswer(key)}
                >
                  <b lang={asked.reply.language}>{asked.labels[key]}</b>
                </button>
              ))}
            </div>
            {answer && (
              <p role="status" className="voice-caption" lang="en">
                Patient answered: {answer.replace("_", " ").toUpperCase()}. Not
                saved to the record; tell the crew.
              </p>
            )}
          </>
        ) : (
          <p className="voice-caption">Pick a question above.</p>
        )}
      </div>
    </div>
  );
}
