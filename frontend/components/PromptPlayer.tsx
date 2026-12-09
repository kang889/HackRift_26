"use client";

import {
  useCallback,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
  type Ref,
} from "react";
import { audioCopy } from "@/lib/audio-copy";
import { debugEvent } from "@/lib/debug";
import { createPlayback, type PlaybackState } from "@/lib/playback";
import { setAudioSession } from "@/lib/audio-session";
import { createPromptMedia } from "@/lib/prompt-media";
import { sampleAudio } from "@/lib/sample-audio";
import { voiceCopy } from "@/lib/voice-copy";
import type { Language } from "@/lib/types";

export type PromptControls = { unlock: () => void; stop: () => void };

export function PromptPlayer({
  promptId,
  language,
  disabled,
  show,
  load,
  onState,
  onLevel,
  ref,
}: {
  promptId: string;
  language: Language;
  disabled: boolean;
  show: boolean;
  load: (id: string, signal: AbortSignal) => Promise<Blob>;
  onState: (state: PlaybackState) => void;
  onLevel: (level: number) => void;
  ref: Ref<PromptControls>;
}) {
  const words = audioCopy(language);
  const labels = voiceCopy(language);
  const [status, setStatus] = useState<PlaybackState>("idle");
  const [voiceOn, setVoiceOn] = useState(true);
  const [tone, setTone] = useState(false);
  const playback = useRef<ReturnType<typeof createPlayback> | null>(null);
  const lastPlayed = useRef("");
  const context = useRef<AudioContext | null>(null);
  const currentLanguage = useRef(language);
  const active = status === "loading" || status === "playing";

  // Input: none (call inside a tap) | Action: allow later prompt audio and route
  // it to the loudspeaker on Safari | Output: none.
  const unlock = useCallback(() => {
    setAudioSession("playback");
    if (typeof AudioContext === "undefined") return;
    try {
      if (context.current?.state === "closed") context.current = null;
      const output = (context.current ??= new AudioContext());
      if (output.state !== "running") void output.resume().catch(() => {});
    } catch {
      // Replaying via the native audio element remains available.
    }
  }, []);
  useImperativeHandle(
    ref,
    () => ({ unlock, stop: () => playback.current?.stop() }),
    [unlock],
  );

  useEffect(() => {
    currentLanguage.current = language;
  }, [language]);

  useEffect(() => {
    const instance = createPlayback({
      create: (blob) => createPromptMedia(blob, context.current, onLevel),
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
          language: currentLanguage.current,
        });
        setStatus(next);
        setTone(fallback);
        onState(next);
        if (next !== "playing") onLevel(0);
      },
    });
    playback.current = instance;
    const stop = () => instance.stop();
    const hidden = () => {
      if (document.hidden) stop();
    };
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", stop);
    return () => {
      stop();
      playback.current = null;
      const audioContext = context.current;
      context.current = null;
      if (audioContext) void audioContext.close().catch(() => {});
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", stop);
    };
  }, [onLevel, onState]);

  const play = useCallback(() => {
    if (!show || !promptId || disabled || document.hidden || !playback.current)
      return;
    lastPlayed.current = promptId;
    void playback.current.start(
      (signal) => load(promptId, signal),
      process.env.NEXT_PUBLIC_DEMO !== "0" ||
        process.env.NEXT_PUBLIC_MOCK === "1"
        ? async () => sampleAudio(true)
        : undefined,
    );
  }, [disabled, lastPlayed, load, promptId, show]);

  useEffect(() => {
    if (!show || disabled) {
      playback.current?.stop();
      return;
    }
    if (voiceOn && lastPlayed.current !== promptId) play();
  }, [disabled, lastPlayed, play, promptId, show, voiceOn]);

  if (!show || !promptId) return null;
  return (
    <div className="voice-playback" lang={language}>
      <div className="voice-links">
        <button
          type="button"
          className="voice-link"
          aria-pressed={voiceOn}
          disabled={disabled && !active}
          onClick={() => {
            if (voiceOn) {
              playback.current?.stop();
              setVoiceOn(false);
            } else {
              unlock();
              setVoiceOn(true);
              play();
            }
          }}
        >
          <svg
            aria-hidden="true"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M3 9v6h4l5 4V5L7 9H3Z" />
            {voiceOn ? (
              <path d="M16 9a4 4 0 0 1 0 6m3-9a8 8 0 0 1 0 12" />
            ) : (
              <path d="m16 10 5 4m0-4-5 4" />
            )}
          </svg>
          {voiceOn ? labels.voiceOff : labels.voiceOn}
        </button>
        {voiceOn && !active && (
          <button
            type="button"
            className="voice-link"
            disabled={disabled}
            onClick={() => {
              unlock();
              play();
            }}
          >
            {labels.replay}
          </button>
        )}
      </div>
      {status === "failed" && (
        <p role="alert" className="voice-alert">
          {words.audioFailed}
        </p>
      )}
      {tone && active && <p className="voice-caption">{words.sampleNotice}</p>}
    </div>
  );
}
