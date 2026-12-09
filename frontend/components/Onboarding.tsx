"use client";

import { useState } from "react";

// Figma onboarding (English). Shown once, before the language is chosen.
const SLIDES = [
  {
    image: "/design/onboarding-1.jpg",
    title: "Speak or tap in your language",
    body: "Answer easily using your voice or touch. Every question can be read aloud.",
  },
  {
    image: "/design/onboarding-2.jpg",
    title: "Share essentials & 'Not Sure'",
    body: "Tell us about current symptoms, medicines, and allergies. If you don't know, choosing 'Not Sure' is always okay.",
  },
  {
    image: "/design/onboarding-3.jpg",
    title: "Show summary to paramedics",
    body: "Your answers automatically generate an English summary for the arriving ambulance crew.",
  },
];

export function Onboarding({ onDone }: { onDone: () => void }) {
  const [index, setIndex] = useState(0);
  const slide = SLIDES[index];
  const last = index === SLIDES.length - 1;
  return (
    <section className="onboarding" lang="en" aria-label="Getting started">
      <div className="onboarding-card">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={slide.image} alt="" />
      </div>
      <div className="onboarding-dots" aria-hidden="true">
        {SLIDES.map((_, i) => (
          <span key={i} data-on={i === index} />
        ))}
      </div>
      <h1 tabIndex={-1} className="voice-heading onboarding-title">
        {slide.title}
      </h1>
      <p className="onboarding-body">{slide.body}</p>
      <div className="onboarding-actions">
        {last ? (
          <button type="button" className="btn btn-action" onClick={onDone}>
            GET STARTED
          </button>
        ) : (
          <>
            <button type="button" className="voice-link" onClick={onDone}>
              SKIP
            </button>
            <button
              type="button"
              className="btn btn-action onboarding-next"
              onClick={() => setIndex(index + 1)}
            >
              NEXT
            </button>
          </>
        )}
      </div>
    </section>
  );
}
