"use client";

import { useId, useState } from "react";
import type { Language } from "@/lib/types";
import { uiCopy } from "@/lib/ui-copy";

const MAX_CHARS = 4000;

/** Input: language, disabled flag, submit handler | Action: lets the patient
 * type an answer instead of speaking | Output: form that sends trimmed text. */
export function TypedAnswer({
  language,
  disabled,
  onSubmit,
}: {
  language: Language;
  disabled: boolean;
  onSubmit: (text: string) => void;
}) {
  const copy = uiCopy(language);
  const id = useId();
  const [text, setText] = useState("");
  const ready = !disabled && text.trim().length > 0;

  function send() {
    if (ready) onSubmit(text.trim());
  }

  return (
    <form
      className="voice-typed"
      lang={language}
      onSubmit={(event) => {
        event.preventDefault();
        send();
      }}
    >
      <p className="voice-divider" aria-hidden="true">
        <span>{copy.orType}</span>
      </p>
      <label htmlFor={id} className="sr-only">
        {copy.typeLabel}
      </label>
      <textarea
        id={id}
        className="voice-textarea"
        rows={3}
        maxLength={MAX_CHARS}
        placeholder={copy.placeholder}
        value={text}
        disabled={disabled}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event) => {
          // Enter adds a line; Ctrl/Cmd+Enter sends, as in most chat inputs.
          if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
            event.preventDefault();
            send();
          }
        }}
      />
      <div className="voice-typed-actions">
        <button type="submit" className="voice-send" disabled={!ready}>
          {copy.sendTyped}
        </button>
      </div>
    </form>
  );
}
