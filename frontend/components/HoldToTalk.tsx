"use client";

import type { RecorderStatus } from "@/lib/use-recorder";

type Props = {
  status: RecorderStatus;
  disabled?: boolean;
  onStart: () => void;
  onStop: () => void;
};

export function HoldToTalk({ status, disabled, onStart, onStop }: Props) {
  const held = status !== "idle";
  return (
    <button
      type="button"
      disabled={disabled || status === "stopping"}
      aria-pressed={held}
      className="btn btn-action aria-pressed:ring-lavender min-h-24 touch-none text-xl select-none aria-pressed:ring-4"
      onPointerDown={(event) => {
        if (event.button !== 0) return;
        event.currentTarget.setPointerCapture(event.pointerId);
        onStart();
      }}
      onPointerUp={() => onStop()}
      onPointerCancel={() => onStop()}
      onLostPointerCapture={() => {
        if (held) onStop();
      }}
      onBlur={() => {
        if (held) onStop();
      }}
      onContextMenu={(event) => event.preventDefault()}
      onKeyDown={(event) => {
        if ((event.key === " " || event.key === "Enter") && !event.repeat) {
          event.preventDefault();
          onStart();
        }
      }}
      onKeyUp={(event) => {
        if (event.key === " " || event.key === "Enter") {
          event.preventDefault();
          onStop();
        }
      }}
      // Screen readers send only a click (detail 0), so toggle for them.
      onClick={(event) => {
        if (event.detail === 0) (held ? onStop : onStart)();
      }}
    >
      {status === "recording"
        ? "Listening… release to send"
        : status === "stopping"
          ? "Preparing recording…"
          : status === "starting"
            ? "Starting microphone…"
            : "Hold to talk"}
    </button>
  );
}
