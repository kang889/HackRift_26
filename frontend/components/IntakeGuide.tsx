"use client";

import { useState } from "react";
import { Mascot } from "./mascot/Mascot";

// Form help only: fixed questions and answers, English, no medical advice.
const COMMON: [string, string][] = [
  [
    "Is anything saved without my say?",
    "No. Each answer is shown back to you first and is only saved when you confirm it. You can skip a question or tap Stop at any time.",
  ],
  [
    "Will the crew see English?",
    "Yes. The paramedic summary is in English. Your own words are kept alongside it.",
  ],
];

const BY_SCREEN: Record<string, [string, string][]> = {
  language: [
    [
      "Can I pick my language manually?",
      "Yes. Tap any language card. You can change it later from the language name at the top.",
    ],
    [
      "What does Auto-Read do?",
      "It reads each question aloud in your language. Use Turn off voice to stop it and Replay to hear it again.",
    ],
  ],
  question: [
    [
      "How do I answer?",
      "Tap the microphone and speak, then tap again to send. You can also type, or choose Not sure or Skip.",
    ],
  ],
};

export function IntakeGuide({
  screen,
  onClose,
}: {
  screen: string;
  onClose: () => void;
}) {
  const [open, setOpen] = useState<number | null>(null);
  const items = [...(BY_SCREEN[screen] ?? []), ...COMMON];
  return (
    <div
      className="guide"
      role="dialog"
      aria-modal="true"
      aria-label="Intake guide"
      lang="en"
    >
      <div className="guide-top">
        <div className="bedside-bar">
          <p className="voice-eyebrow">Lantern / Form help</p>
          <button type="button" className="bedside-close" onClick={onClose}>
            Close ×
          </button>
        </div>
        <div className="guide-title">
          <span className="guide-mascot">
            <Mascot state="idle" forceStatic />
          </span>
          <h2>Intake guide</h2>
        </div>
      </div>
      <div className="guide-body">
        <p className="voice-eyebrow">Choose a question</p>
        {items.map(([question, answer], index) => (
          <div key={question} className="summary-card">
            <button
              type="button"
              className="guide-question"
              aria-expanded={open === index}
              onClick={() => setOpen(open === index ? null : index)}
            >
              {question}
              <span aria-hidden="true">{open === index ? "⌃" : "›"}</span>
            </button>
            {open === index && <p>{answer}</p>}
          </div>
        ))}
      </div>
      <p className="guide-foot">
        Helps with this form, not medical advice. Follow the ambulance
        dispatcher&apos;s instructions.
      </p>
    </div>
  );
}
