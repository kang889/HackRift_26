"use client";

import { useState } from "react";
import { exactSentence, ONSET_RANGES, rangeFor } from "@/lib/onset";

// Exact time and range options from the Figma onset screen. English only.
export function OnsetInputs({
  disabled,
  onSend,
}: {
  disabled: boolean;
  onSend: (text: string) => void;
}) {
  const [exact, setExact] = useState("");
  // Measured when the time is entered, not on every render.
  const [minutes, setMinutes] = useState<number | null>(null);
  return (
    <div className="onset" lang="en">
      <section className="summary-card">
        <h2>Exact Date &amp; Time (if known)</h2>
        <input
          type="datetime-local"
          className="voice-textarea"
          aria-label="Exact date and time"
          value={exact}
          disabled={disabled}
          onChange={(event) => {
            const value = event.target.value;
            setExact(value);
            setMinutes(
              value
                ? Math.round((Date.now() - new Date(value).getTime()) / 60000)
                : null,
            );
          }}
        />
        <p className="onset-range">
          Calculated Time Range: {minutes === null ? "—" : rangeFor(minutes)}
        </p>
        <button
          type="button"
          className="btn btn-soft"
          disabled={disabled || minutes === null || minutes < 0}
          onClick={() => onSend(exactSentence(exact))}
        >
          Use this time
        </button>
      </section>
      <p className="voice-eyebrow">Or choose a time range</p>
      <div className="grid gap-2">
        {ONSET_RANGES.map(([label, sentence]) => (
          <button
            key={label}
            type="button"
            className="voice-card"
            disabled={disabled}
            onClick={() => onSend(sentence)}
          >
            <b>{label}</b>
          </button>
        ))}
      </div>
    </div>
  );
}
