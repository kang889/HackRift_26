"use client";

import { useCallback, useEffect, useRef, useState } from "react";

// Provisional limits from BUILD; confirm these formats/limits with R2.
const MAX_BYTES = 3_000_000;
const MAX_SECONDS = 20;
const MIME_TYPES = ["audio/webm;codecs=opus", "audio/mp4", "audio/webm"];
type State =
  "idle" | "requesting" | "recording" | "stopping" | "ready" | "error";
const button =
  "min-h-12 rounded-xl border border-slate-300 px-5 py-3 font-semibold focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700 disabled:opacity-50";

export default function Recorder() {
  const [state, setState] = useState<State>("idle");
  const [message, setMessage] = useState(
    "Microphone off. Record fictional information only.",
  );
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
      setMessage("Recording cleared. Start again when you are ready.");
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
    if (busy.current) return;
    discard();
    const id = session.current;
    busy.current = true;
    setClip(null);
    setSeconds(0);
    setState("requesting");
    setMessage("Allow microphone access in your browser, or cancel below.");
    let acquired: MediaStream | null = null;
    try {
      if (
        !window.isSecureContext ||
        !navigator.mediaDevices?.getUserMedia ||
        typeof MediaRecorder === "undefined"
      ) {
        throw new Error(
          "Recording needs a supported browser on HTTPS or localhost.",
        );
      }
      const mimeType = MIME_TYPES.find((type) =>
        MediaRecorder.isTypeSupported(type),
      );
      if (!mimeType)
        throw new Error(
          "This browser cannot record the supported WebM or MP4 formats. Try another browser.",
        );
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
      let failure = "";
      capture.ondataavailable = (event) => {
        if (session.current !== id || failure) return;
        bytes += event.data.size;
        if (bytes > MAX_BYTES) {
          failure =
            "Recording exceeded 3 MB and was discarded. Please record a shorter answer.";
          chunks.length = 0;
          stop();
        } else if (event.data.size) chunks.push(event.data);
      };
      capture.onerror = () => {
        if (session.current !== id) return;
        discard();
        setState("error");
        setMessage("Recording failed. Check your microphone and try again.");
      };
      capture.onstop = () => {
        if (session.current !== id) return;
        release();
        busy.current = false;
        recorder.current = null;
        const blob = new Blob(chunks, { type: capture.mimeType || mimeType });
        if (failure || !blob.size) {
          setState("error");
          setMessage(failure || "No audio was captured. Please record again.");
          return;
        }
        url.current = URL.createObjectURL(blob);
        setClip({ url: url.current, size: blob.size });
        setState("ready");
        setMessage(
          "Microphone off. Listen to your recording below. It has not been uploaded.",
        );
      };
      acquired.getAudioTracks().forEach((track) =>
        track.addEventListener("ended", () => {
          if (session.current === id && capture.state === "recording") stop();
        }),
      );
      capture.start(250);
      setState("recording");
      setMessage(
        "Recording — press Stop when finished. Automatically stops after 20 seconds.",
      );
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
          ? "Microphone access was denied. Allow it in the browser site settings, then try again."
          : name === "NotFoundError"
            ? "No microphone was found. Connect one and try again."
            : name === "NotReadableError"
              ? "Your microphone is unavailable. Close other apps using it and try again."
              : error instanceof Error
                ? error.message
                : "Unable to record. Please try again.",
      );
    }
  }

  return (
    <section
      lang="en"
      aria-label="Microphone recording"
      className="space-y-4 rounded-xl border border-slate-300 p-4"
    >
      <h2 className="font-semibold">Try your microphone</h2>
      <p className="text-sm">
        Audio stays temporarily in this browser tab. Leaving this screen or
        changing questions discards it. Maximum 20 seconds / 3 MB.
      </p>
      <p role={state === "error" ? "alert" : "status"}>{message}</p>
      {state === "recording" && (
        <p>
          Recording: {seconds} / {MAX_SECONDS} seconds
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        {state === "recording" ? (
          <button className={button} onClick={stop}>
            Stop recording
          </button>
        ) : (
          <button
            className={button}
            disabled={state === "requesting" || state === "stopping"}
            onClick={() => void start()}
          >
            {clip ? "Record again" : "Start recording"}
          </button>
        )}
        <button
          className={button}
          onClick={() => {
            discard();
            setClip(null);
            setState("idle");
            setMessage("Recording cleared. Microphone off.");
          }}
        >
          Cancel / discard
        </button>
      </div>
      {clip && (
        <div className="space-y-2">
          <audio
            ref={player}
            aria-label="Your recorded audio"
            className="w-full"
            src={clip.url}
            controls
            onError={() =>
              setMessage(
                "Playback failed. Try recording again in another supported browser.",
              )
            }
          />
          <p className="text-sm">
            {Math.ceil(clip.size / 1000)} KB · Local preview only
          </p>
        </div>
      )}
    </section>
  );
}
