"use client";

import type { Language } from "@/lib/types";
import { uiCopy } from "@/lib/ui-copy";
import type { RecorderStatus } from "@/lib/use-recorder";
import { voiceCopy } from "@/lib/voice-copy";

export function TalkButton({
  status,
  language,
  disabled,
  label,
  onStart,
  onStop,
}: {
  status: RecorderStatus;
  language: Language;
  disabled: boolean;
  label?: string;
  onStart: () => void;
  onStop: () => void;
}) {
  const recording = status === "recording";
  const copy = uiCopy(language);
  const voice = voiceCopy(language);
  return (
    <button
      type="button"
      className="voice-mic"
      disabled={disabled || status === "starting" || status === "stopping"}
      aria-pressed={recording}
      onClick={recording ? onStop : onStart}
    >
      <span className="voice-mic-icon">
        <svg
          aria-hidden="true"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.7"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          {recording ? (
            <path d="M8 8h8v8H8z" fill="currentColor" strokeLinejoin="round" />
          ) : (
            <>
              <rect x="9" y="3" width="6" height="12" rx="3" />
              <path d="M6 11a6 6 0 0 0 12 0m-6 6v4m-3 0h6" />
            </>
          )}
        </svg>
      </span>
      <span>
        {status === "starting"
          ? copy.startingMic
          : status === "stopping"
            ? copy.preparing
            : recording
              ? voice.send
              : (label ?? voice.start)}
      </span>
    </button>
  );
}
