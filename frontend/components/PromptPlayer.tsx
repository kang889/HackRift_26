"use client";

// Adapted from Fuzzook's prompt-player (origin/R3). Plays the server's prompt
// audio, falling back to a test tone when there is none (demo mode, TTS down).
import { useCallback, useEffect, useRef, useState } from "react";
import { audioCopy } from "@/lib/audio-copy";
import { debugEvent } from "@/lib/debug";
import { sampleAudio } from "@/lib/sample-audio";
import type { Language } from "@/lib/types";

type Props = {
  language: Language;
  disabled: boolean;
  load: () => Promise<Blob>;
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
  const [status, setStatus] = useState<"idle" | "playing" | "failed">("idle");
  const [tone, setTone] = useState(false);
  const audio = useRef<HTMLAudioElement | null>(null);
  const timeout = useRef<number | undefined>(undefined);
  const attempt = useRef(0);

  const release = useCallback(() => {
    attempt.current += 1;
    window.clearTimeout(timeout.current);
    if (audio.current) {
      audio.current.pause();
      URL.revokeObjectURL(audio.current.src);
      audio.current = null;
    }
    onPlaying(false);
  }, [onPlaying]);

  useEffect(() => {
    const cancel = () => {
      release();
      setStatus("idle");
    };
    const hidden = () => document.hidden && cancel();
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", cancel);
    return () => {
      release();
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", cancel);
    };
  }, [release]);

  async function play(fallback = false) {
    release();
    const mine = attempt.current;
    const fail = () => {
      if (mine !== attempt.current) return;
      debugEvent("playback", {
        event: "failed",
        error_code: fallback ? "fallback_audio_failed" : "primary_audio_failed",
        language,
      });
      if (!fallback) return void play(true);
      release();
      setStatus("failed");
    };
    // Lock recording before anything loads so the mic never hears the prompt.
    setStatus("playing");
    onPlaying(true);
    debugEvent("playback", {
      event: fallback ? "fallback" : "playing",
      source: fallback ? "test_tone" : "backend",
      language,
    });
    setTone(fallback);
    let sound: Blob;
    try {
      sound = fallback ? sampleAudio(true) : await load();
    } catch {
      return fail();
    }
    if (mine !== attempt.current) return;
    const player = new Audio(URL.createObjectURL(sound));
    audio.current = player;
    player.onended = () => {
      if (mine !== attempt.current) return;
      release();
      setStatus("idle");
      debugEvent("playback", { event: "stopped", language });
    };
    player.onerror = fail;
    timeout.current = window.setTimeout(fail, 8000);
    try {
      await player.play();
      // This is a startup deadline, not a limit on spoken message duration.
      window.clearTimeout(timeout.current);
    } catch {
      fail();
    }
  }

  return (
    <div lang={language}>
      <button
        type="button"
        className="btn btn-quiet text-base"
        disabled={disabled}
        onClick={() => {
          if (status !== "playing") return void play();
          release();
          setStatus("idle");
        }}
      >
        {status === "playing"
          ? words.stopAudio
          : process.env.NEXT_PUBLIC_DEMO === "0"
            ? (label ?? "▶ Play question")
            : words.play}
      </button>
      <p role="status" className="text-muted mt-1 text-sm">
        {status === "failed"
          ? words.audioFailed
          : tone
            ? words.sampleNotice
            : status === "playing"
              ? "Playing…"
              : ""}
      </p>
    </div>
  );
}
