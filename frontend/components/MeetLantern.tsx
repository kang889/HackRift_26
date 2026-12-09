"use client";

import { Mascot } from "./mascot/Mascot";

// Figma "Meet Lantern" start screen (English).
const POINTS: [string, string, string][] = [
  ["Tap or speak in your language", "Answer using voice or touch.", "mic"],
  [
    "Share problem, medicines & allergies",
    "Share what you know while waiting for the ambulance.",
    "pill",
  ],
  [
    "Show the English summary to paramedics",
    "The crew can read your answers in English.",
    "doc",
  ],
];

const ICONS: Record<string, string> = {
  mic: "M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Zm-6 8a6 6 0 0 0 12 0m-6 6v4",
  pill: "m10.5 20.5-6-6a4.2 4.2 0 0 1 6-6l6 6a4.2 4.2 0 0 1-6 6ZM8 11l5 5",
  doc: "M7 3h7l4 4v14H7V3Zm6 0v5h5M10 13h5M10 17h5",
};

export function MeetLantern({
  languageName,
  onContinue,
  onChangeLanguage,
}: {
  languageName: string;
  onContinue: () => void;
  onChangeLanguage: () => void;
}) {
  return (
    <section className="meet" lang="en" aria-label="Getting started">
      <p className="meet-pill">{languageName}</p>
      <p className="meet-bubble">I&apos;ll guide you, one step at a time.</p>
      <div className="meet-mascot">
        <Mascot state="idle" forceStatic />
      </div>
      <h1 tabIndex={-1} className="voice-heading meet-title">
        Meet Lantern
      </h1>
      <div className="grid gap-3">
        {POINTS.map(([title, body, icon]) => (
          <div key={title} className="voice-card meet-point">
            <span className="voice-card-icon">
              <svg
                aria-hidden="true"
                width="24"
                height="24"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.7"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d={ICONS[icon]} />
              </svg>
            </span>
            <span>
              <b>{title}</b>
              <small>{body}</small>
            </span>
          </div>
        ))}
      </div>
      <p className="voice-caption">
        If you don&apos;t know an answer, choose &ldquo;Not Sure&rdquo; where
        available.
      </p>
      <button type="button" className="btn btn-dark" onClick={onContinue}>
        Continue
      </button>
      <button type="button" className="voice-link" onClick={onChangeLanguage}>
        ← Change language
      </button>
    </section>
  );
}
