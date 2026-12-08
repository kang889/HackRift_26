"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Button from "./button";
import PromptPlayer from "./prompt-player";
import { audioCopy } from "./audio-copy";
import type { Language } from "./interview-fixtures";

// Provisional limits from BUILD; confirm these formats/limits with R2.
const MAX_BYTES = 3_000_000;
const MAX_SECONDS = 20;
const MIME_TYPES = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"];
type State =
  "idle" | "requesting" | "recording" | "stopping" | "ready" | "error";
export default function Recorder({ language }: { language: Language }) {
  const text = audioCopy[language];
  const [promptPlaying, setPromptPlaying] = useState(false);
  const promptLock = useRef(false);
  const [state, setState] = useState<State>("idle");
  const [message, setMessage] = useState<keyof typeof text>("idle");
  const [seconds, setSeconds] = useState(0);
  const [clip, setClip] = useState<{ url: string; size: number } | null>(null);
  const session = useRef(0);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const deadline = useRef<ReturnType<typeof setTimeout> | null>(null);
  const url = useRef<string | null>(null);
  const player = useRef<HTMLAudioElement>(null);
  const busy = useRef(false);

  const beginPrompt = useCallback(() => {
    if (busy.current) return false;
    player.current?.pause();
    promptLock.current = true;
    setPromptPlaying(true);
    return true;
  }, []);
  const finishPrompt = useCallback(() => {
    promptLock.current = false;
    setPromptPlaying(false);
  }, []);

  const release = useCallback(() => {
    if (timer.current) clearInterval(timer.current);
    if (deadline.current) clearTimeout(deadline.current);
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
  }, []);
  const discard = useCallback(() => {
    session.current++;
    const current = recorder.current;
    if (current && current.state !== "inactive") current.stop();
    recorder.current = null;
    release();
    player.current?.pause();
    if (url.current) URL.revokeObjectURL(url.current);
    url.current = null;
    busy.current = false;
  }, [release]);
  useEffect(() => {
    // Cancel pending permission and capture on navigation, backgrounding or unmount.
    function cancel() {
      discard();
      setClip(null);
      setState("idle");
      setMessage("cleared");
    }
    function visibility() {
      if (document.hidden) cancel();
    }
    document.addEventListener("visibilitychange", visibility);
    window.addEventListener("pagehide", cancel);
    return () => {
      discard();
      document.removeEventListener("visibilitychange", visibility);
      window.removeEventListener("pagehide", cancel);
    };
  }, [discard]);

  function stop() {
    if (recorder.current?.state === "recording") {
      setState("stopping");
      recorder.current.stop();
      release();
    }
  }
  async function start() {
    if (busy.current || promptLock.current) return;
    discard();
    const id = session.current;
    busy.current = true;
    setClip(null);
    setSeconds(0);
    setState("requesting");
    setMessage("requesting");
    let acquired: MediaStream | null = null;
    try {
      if (
        !window.isSecureContext ||
        !navigator.mediaDevices?.getUserMedia ||
        typeof MediaRecorder === "undefined"
      ) {
        throw new Error("unsupported");
      }
      const mimeType = MIME_TYPES.find((type) =>
        MediaRecorder.isTypeSupported(type),
      );
      if (!mimeType) throw new Error("format");
      acquired = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (session.current !== id) {
        acquired.getTracks().forEach((track) => track.stop());
        return;
      }
      stream.current = acquired;
      const capture = new MediaRecorder(acquired, { mimeType });
      recorder.current = capture;
      const chunks: Blob[] = [];
      let bytes = 0;
      let failure: keyof typeof text | "" = "";
      capture.ondataavailable = (event) => {
        if (session.current !== id || failure) return;
        bytes += event.data.size;
        if (bytes > MAX_BYTES) {
          failure = "oversized";
          chunks.length = 0;
          stop();
        } else if (event.data.size) chunks.push(event.data);
      };
      capture.onerror = () => {
        if (session.current !== id) return;
        discard();
        setState("error");
        setMessage("failed");
      };
      capture.onstop = () => {
        if (session.current !== id) return;
        release();
        busy.current = false;
        recorder.current = null;
        const blob = new Blob(chunks, { type: capture.mimeType || mimeType });
        if (failure || !blob.size) {
          setState("error");
          setMessage(failure || "empty");
          return;
        }
        url.current = URL.createObjectURL(blob);
        setClip({ url: url.current, size: blob.size });
        setState("ready");
        setMessage("ready");
      };
      acquired.getAudioTracks().forEach((track) =>
        track.addEventListener("ended", () => {
          if (session.current === id && capture.state === "recording") stop();
        }),
      );
      capture.start(250);
      setState("recording");
      setMessage("recording");
      const began = performance.now();
      timer.current = setInterval(
        () =>
          setSeconds(
            Math.min(
              MAX_SECONDS,
              Math.floor((performance.now() - began) / 1000),
            ),
          ),
        250,
      );
      deadline.current = setTimeout(() => {
        setSeconds(MAX_SECONDS);
        stop();
      }, MAX_SECONDS * 1000);
    } catch (error) {
      acquired?.getTracks().forEach((track) => track.stop());
      if (session.current !== id) return;
      release();
      busy.current = false;
      setState("error");
      const name = error instanceof Error ? error.name : "";
      setMessage(
        name === "NotAllowedError"
          ? "denied"
          : name === "NotFoundError"
            ? "missing"
            : name === "NotReadableError"
              ? "busy"
              : error instanceof Error &&
                  (error.message === "unsupported" ||
                    error.message === "format")
                ? error.message
                : "failed",
      );
    }
  }

  return (
    <div lang={language} className="min-w-0 space-y-4">
      <PromptPlayer
        language={language}
        disabled={
          state === "requesting" ||
          state === "recording" ||
          state === "stopping"
        }
        onBegin={beginPrompt}
        onFinish={finishPrompt}
      />
      <section
        aria-label={text.title}
        className="min-w-0 space-y-4 rounded-xl border border-slate-300 p-4"
      >
        <h2 className="font-semibold">{text.title}</h2>
        <p className="text-sm leading-6">{text.notice}</p>
        <p
          role={
            state === "error" || message === "playbackError"
              ? "alert"
              : "status"
          }
        >
          {text[message]}
        </p>
        {state === "recording" && (
          <p>
            {text.timer}: {seconds} / {MAX_SECONDS} {text.seconds}
          </p>
        )}
        <div className="flex flex-col gap-3 sm:flex-row sm:flex-wrap">
          {state === "recording" ? (
            <Button onClick={stop}>{text.stop}</Button>
          ) : (
            <Button
              disabled={
                promptPlaying || state === "requesting" || state === "stopping"
              }
              onClick={() => void start()}
            >
              {clip ? text.again : text.start}
            </Button>
          )}
          <Button
            onClick={() => {
              discard();
              setClip(null);
              setState("idle");
              setMessage("cleared");
            }}
          >
            {text.discard}
          </Button>
        </div>
        {clip && (
          <div className="min-w-0 space-y-2">
            <audio
              ref={player}
              aria-label={text.preview}
              className="w-full min-w-0"
              src={clip.url}
              controls={!promptPlaying}
              onPlay={() => {
                if (promptLock.current || busy.current) player.current?.pause();
              }}
              onError={() => setMessage("playbackError")}
            />
            <p className="text-sm">
              {Math.ceil(clip.size / 1000)} KB · {text.local}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
