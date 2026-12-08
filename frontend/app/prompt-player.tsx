"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Button from "./button";
import { audioCopy } from "./audio-copy";
import type { Language } from "./interview-fixtures";
import { sampleAudio } from "./sample-audio";

export default function PromptPlayer({
  language,
  disabled,
  onBegin,
  onFinish,
}: {
  language: Language;
  disabled: boolean;
  onBegin: () => boolean;
  onFinish: () => void;
}) {
  const text = audioCopy[language];
  const [status, setStatus] = useState<
    "idle" | "loading" | "playing" | "fallback" | "audioFailed" | "finished"
  >("idle");
  const [simulate, setSimulate] = useState(false);
  const audio = useRef<HTMLAudioElement | null>(null);
  const url = useRef<string | null>(null);
  const attempt = useRef(0);
  const timeout = useRef<ReturnType<typeof setTimeout> | null>(null);
  const active =
    status === "loading" || status === "playing" || status === "fallback";
  const cleanup = useCallback(() => {
    attempt.current++;
    if (timeout.current) clearTimeout(timeout.current);
    if (audio.current) {
      audio.current.onended = null;
      audio.current.onerror = null;
      audio.current.pause();
      audio.current.removeAttribute("src");
      audio.current.load();
    }
    audio.current = null;
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = null;
    onFinish();
  }, [onFinish]);
  useEffect(() => {
    function stop() {
      cleanup();
      setStatus("idle");
    }
    function visibility() {
      if (document.hidden) stop();
    }
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("pagehide", stop);
    return () => {
      cleanup();
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("pagehide", stop);
    };
  }, [cleanup]);
  async function play(fallback = false) {
    cleanup();
    if (!onBegin()) return;
    const id = attempt.current;
    setStatus(fallback ? "fallback" : "loading");
    let failed = false;
    function fail() {
      if (failed || id !== attempt.current) return;
      failed = true;
      if (!fallback) void play(true);
      else {
        cleanup();
        setStatus("audioFailed");
      }
    }
    try {
      if (simulate && !fallback) throw new Error("Simulated primary failure");
      url.current = URL.createObjectURL(sampleAudio(fallback));
      const player = new Audio(url.current);
      audio.current = player;
      player.onended = () => {
        if (id === attempt.current) {
          cleanup();
          setStatus("finished");
        }
      };
      player.onerror = fail;
      timeout.current = setTimeout(fail, 8000);
      await player.play();
      if (id !== attempt.current) return;
      setStatus(fallback ? "fallback" : "playing");
    } catch {
      fail();
    }
  }
  return (
    <section
      aria-label={text.prompt}
      className="space-y-3 rounded-xl bg-slate-100 p-4"
    >
      <h2 className="font-semibold">{text.prompt}</h2>
      <p className="text-sm leading-6">{text.sampleNotice}</p>
      <p role={status === "audioFailed" ? "alert" : "status"}>
        {status === "idle" ? (disabled ? text.waiting : "") : text[status]}
      </p>
      <Button
        disabled={disabled}
        onClick={() => (active ? (cleanup(), setStatus("idle")) : void play())}
      >
        {active ? text.stopAudio : text.play}
      </Button>
      <details>
        <summary className="cursor-pointer py-3 focus-visible:outline-2 focus-visible:outline-teal-700">
          {text.demo}
        </summary>
        <label className="flex min-h-12 items-start gap-3 py-3">
          <input
            type="checkbox"
            className="mt-1 size-5 shrink-0 accent-teal-700"
            checked={simulate}
            disabled={active}
            onChange={(event) => setSimulate(event.target.checked)}
          />
          {text.testFailure}
        </label>
      </details>
    </section>
  );
}
