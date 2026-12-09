"use client";

import { useState } from "react";
import { shellCopy } from "@/lib/shell-copy";
import type { Language } from "@/lib/types";

const IMAGES = [
  "/design/onboarding-1.jpg",
  "/design/onboarding-2.jpg",
  "/design/onboarding-3.jpg",
];

export function Onboarding({
  language,
  onDone,
}: {
  language: Language;
  onDone: () => void;
}) {
  const copy = shellCopy(language);
  const [index, setIndex] = useState(0);
  const [title, body] = copy.slides[index];
  const last = index === copy.slides.length - 1;
  return (
    <section
      className="onboarding"
      lang={language}
      aria-label="Getting started"
    >
      <div className="onboarding-card">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={IMAGES[index]} alt="" />
      </div>
      <div className="onboarding-dots" aria-hidden="true">
        {copy.slides.map((_, i) => (
          <span key={i} data-on={i === index} />
        ))}
      </div>
      <h1 tabIndex={-1} className="voice-heading onboarding-title">
        {title}
      </h1>
      <p className="onboarding-body">{body}</p>
      <div className="onboarding-actions">
        {last ? (
          <button type="button" className="btn btn-action" onClick={onDone}>
            {copy.start}
          </button>
        ) : (
          <>
            <button type="button" className="voice-link" onClick={onDone}>
              {copy.skip}
            </button>
            <button
              type="button"
              className="btn btn-action onboarding-next"
              onClick={() => setIndex(index + 1)}
            >
              {copy.next}
            </button>
          </>
        )}
      </div>
    </section>
  );
}
