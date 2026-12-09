"use client";

import type { Language } from "@/lib/types";
import { uiCopy } from "@/lib/ui-copy";
import type { RecorderStatus } from "@/lib/use-recorder";

type Props = {
  status: RecorderStatus;
  language: Language;
  disabled?: boolean;
  onStart: () => void;
  onStop: () => void;
};

/** Input: recorder status, language | Action: press-and-hold recording button |
 * Output: button labelled in the patient's language. */
export function HoldToTalk({
  status,
  language,
  disabled,
  onStart,
  onStop,
}: Props) {
  const held = status !== "idle";
  const copy = uiCopy(language);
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
        ? copy.listening
        : status === "stopping"
          ? copy.preparing
          : status === "starting"
            ? copy.startingMic
            : copy.hold}
    </button>
  );
}
