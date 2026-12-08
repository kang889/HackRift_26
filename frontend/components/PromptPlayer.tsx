"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { audioCopy } from "@/lib/audio-copy";
import { debugEvent } from "@/lib/debug";
import { sampleAudio } from "@/lib/sample-audio";
import { createPlayback, type PlaybackState } from "@/lib/playback";
import type { Language } from "@/lib/types";

type Props = {
  language: Language;
  disabled: boolean;
  load: (signal: AbortSignal) => Promise<Blob>;
  onPlaying: (playing: boolean) => void;
  label?: string;
};

export function PromptPlayer({
  language,
  disabled,
  load,
  onPlaying,
  label,
}: Props) {
  const words = audioCopy(language);
  const [status, setStatus] = useState<PlaybackState>("idle");
  const [tone, setTone] = useState(false);
  const playback = useRef<ReturnType<typeof createPlayback> | null>(null);
  const active = status === "loading" || status === "playing";
  const stop = useCallback(() => playback.current?.stop(), []);
  useEffect(() => {
    const instance = createPlayback({
      create(blob) {
        const url = URL.createObjectURL(blob);
        const media = new Audio(url);
        return {
          media,
          dispose() {
            media.onended = null;
            media.onerror = null;
            media.onplaying = null;
            media.onwaiting = null;
            media.pause();
            media.removeAttribute("src");
            media.load();
            URL.revokeObjectURL(url);
          },
        };
      },
      schedule(callback, ms) {
        const id = window.setTimeout(callback, ms);
        return () => window.clearTimeout(id);
      },
      change(next, fallback) {
        debugEvent("playback", {
          event:
            next === "loading"
              ? fallback
                ? "fallback"
                : "start_requested"
              : next === "playing"
                ? "playing"
                : next === "failed"
                  ? "failed"
                  : "stopped",
          source: fallback ? "test_tone" : "backend",
          language,
        });
        setStatus(next);
        setTone(fallback);
        onPlaying(next === "loading" || next === "playing");
      },
    });
    playback.current = instance;
    const hidden = () => {
      if (document.hidden) instance.stop();
    };
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", stop);
    return () => {
      instance.stop();
      playback.current = null;
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", stop);
    };
  }, [language, onPlaying, stop]);
  useEffect(() => {
    if (disabled) stop();
  }, [disabled, stop]);

  return (
    <div lang={language}>
      <button
        type="button"
        className="btn btn-quiet text-base"
        disabled={disabled && !active}
        onClick={() =>
          active
            ? stop()
            : void playback.current?.start(
                load,
                process.env.NEXT_PUBLIC_DEMO !== "0"
                  ? async () => sampleAudio(true)
                  : undefined,
              )
        }
      >
        {active ? words.stopAudio : (label ?? words.play)}
      </button>
      <p
        role={status === "failed" ? "alert" : "status"}
        className="text-muted mt-1 text-sm"
      >
        {status === "failed"
          ? words.audioFailed
          : tone && active
            ? words.sampleNotice
            : status === "loading"
              ? words.loading
              : status === "playing"
                ? words.playing
                : ""}
      </p>
    </div>
  );
}
