"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { debugEvent } from "./debug";
import { observeAudioLevel } from "./audio-level";
import { setAudioSession } from "./audio-session";
import { startPcmCapture, type PcmCapture } from "./pcm-capture";

// Limits match R2-04 (backend/app/audio.py).
const MAX_BYTES = 3_000_000;
const MIN_MS = 300;
const MAX_MS = 19_500;
const WAV_HEADER = 44;
const MIME_TYPES = [
  "audio/webm;codecs=opus",
  "audio/mp4",
  "audio/ogg;codecs=opus",
  "audio/webm",
];

export type RecorderStatus = "idle" | "starting" | "recording" | "stopping";
// Keys into audio-copy, plus "short" which only hold-to-talk needs.
export type RecorderError =
  | "denied"
  | "missing"
  | "busy"
  | "failed"
  | "unsupported"
  | "empty"
  | "oversized"
  | "short";

/** Input: none | Action: pick the capture method | Output: true for WAV.
 * Safari (navigator.audioSession is WebKit-only) records answers as MP4 that
 * fail on the server, while its WAV capture works for language detection.
 * Chromium and Firefox keep their compact Opus recorder, so they are unchanged. */
function preferWav() {
  if (typeof AudioWorkletNode === "undefined") return false;
  if (typeof MediaRecorder === "undefined") return true;
  if ("audioSession" in navigator) return true;
  return !MIME_TYPES.some(
    (type) => type !== "audio/mp4" && MediaRecorder.isTypeSupported(type),
  );
}

function describe(error: unknown): RecorderError {
  const name = error instanceof DOMException ? error.name : "";
  if (name === "NotAllowedError" || name === "SecurityError") return "denied";
  if (name === "NotFoundError") return "missing";
  if (name === "NotReadableError") return "busy";
  return "failed";
}

export function useRecorder(
  onRecorded: (audio: Blob) => void,
  onLevel?: (level: number) => void,
) {
  const [status, setStatus] = useState<RecorderStatus>("idle");
  const [error, setError] = useState<RecorderError | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const timer = useRef<number | undefined>(undefined);
  // Bumped on release/cancel so a late permission grant never starts recording.
  const attempt = useRef(0);
  const discard = useRef(false);
  const opening = useRef(false);
  const streamRef = useRef<MediaStream | null>(null);
  const releaseMeter = useRef<(() => void) | undefined>(undefined);
  const pcm = useRef<PcmCapture | null>(null);
  const pcmStarted = useRef(0);
  const deliver = useRef(onRecorded);

  useEffect(() => {
    deliver.current = onRecorded;
  }, [onRecorded]);

  // Input: finished clip, its length in ms | Action: reject empty, too short
  // or too large clips; otherwise hand it on | Output: none.
  const finalize = useCallback((audio: Blob, duration: number) => {
    const empty =
      audio.type === "audio/wav" ? audio.size <= WAV_HEADER : audio.size === 0;
    if (empty) {
      setError("empty");
      debugEvent("recorder", { event: "error", error_code: "empty" });
    } else if (duration < MIN_MS) {
      setError("short");
      debugEvent("recorder", {
        event: "error",
        error_code: "short",
        duration_ms: duration,
      });
    } else if (audio.size > MAX_BYTES) {
      setError("oversized");
      debugEvent("recorder", {
        event: "error",
        error_code: "oversized",
        bytes: audio.size,
      });
    } else {
      debugEvent("recorder", {
        event: "clip_ready",
        bytes: audio.size,
        mime: audio.type,
        duration_ms: duration,
      });
      deliver.current(audio);
    }
  }, []);

  const stop = useCallback(
    (keep: boolean = true) => {
      debugEvent("recorder", { event: keep ? "stop_requested" : "discarded" });
      attempt.current += 1;
      window.clearTimeout(timer.current);
      opening.current = false;
      releaseMeter.current?.();
      releaseMeter.current = undefined;
      // Cancellation remains sticky until the next capture, even after an
      // automatic stop followed by the user's pointer-up.
      if (!keep) discard.current = true;
      const capture = pcm.current;
      if (capture) {
        // WAV capture ends synchronously: no encoder to flush.
        pcm.current = null;
        if (discard.current) capture.cancel();
        else finalize(capture.finish(), performance.now() - pcmStarted.current);
        setAudioSession("playback");
        setStatus("idle");
      }
      if (recorder.current?.state === "recording") {
        setStatus("stopping");
        recorder.current.stop();
      } else if (!recorder.current) setStatus("idle");
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    },
    [finalize],
  );

  const start = useCallback(async () => {
    if (opening.current || recorder.current || pcm.current) return;
    debugEvent("recorder", { event: "start_requested" });
    setError(null);
    // mediaDevices is missing on plain http except localhost.
    if (
      !navigator.mediaDevices ||
      (typeof MediaRecorder === "undefined" &&
        typeof AudioWorkletNode === "undefined")
    ) {
      setError("unsupported");
      debugEvent("recorder", { event: "error", error_code: "unsupported" });
      return;
    }
    const mine = ++attempt.current;
    opening.current = true;
    setStatus("starting");
    let stream: MediaStream;
    try {
      setAudioSession("play-and-record");
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (reason) {
      setAudioSession("playback");
      if (mine !== attempt.current) return;
      opening.current = false;
      setError(describe(reason));
      debugEvent("recorder", { event: "error", error_code: describe(reason) });
      setStatus("idle");
      return;
    }
    // Input: none | Action: free the microphone and restore speaker output |
    // Output: none.
    const release = () => {
      stream.getTracks().forEach((track) => track.stop());
      setAudioSession("playback");
    };
    if (mine !== attempt.current) {
      release();
      return;
    }
    streamRef.current = stream;
    if (preferWav()) {
      try {
        const capture = await startPcmCapture(stream, onLevel);
        if (mine !== attempt.current) {
          capture.cancel();
          release();
          return;
        }
        opening.current = false;
        discard.current = false;
        pcm.current = capture;
        pcmStarted.current = performance.now();
        stream.getAudioTracks()[0]?.addEventListener("ended", () => stop());
        debugEvent("recorder", {
          event: "recording_started",
          mime: "audio/wav",
        });
        setStatus("recording");
        timer.current = window.setTimeout(() => stop(), MAX_MS);
        return;
      } catch {
        if (mine !== attempt.current) {
          release();
          return;
        }
        if (typeof MediaRecorder === "undefined") {
          release();
          streamRef.current = null;
          opening.current = false;
          setError("unsupported");
          setStatus("idle");
          return;
        }
        // Otherwise fall back to the browser's own recorder below.
      }
    }
    opening.current = false;
    try {
      const mimeType = MIME_TYPES.find((type) =>
        MediaRecorder.isTypeSupported(type),
      );
      if (!mimeType) {
        release();
        streamRef.current = null;
        setError("unsupported");
        setStatus("idle");
        return;
      }
      const next = new MediaRecorder(stream, {
        mimeType,
        audioBitsPerSecond: 64_000,
      });
      const chunks: Blob[] = [];
      const started = performance.now();
      let bytes = 0;
      next.ondataavailable = (event) => {
        if (discard.current || recorder.current !== next) return;
        bytes += event.data.size;
        if (bytes > MAX_BYTES) {
          chunks.length = 0;
          setError("oversized");
          stop(false);
        } else chunks.push(event.data);
      };
      next.onerror = () => {
        if (recorder.current !== next) return;
        stop(false);
        release();
        recorder.current = null;
        next.onstop = null;
        next.ondataavailable = null;
        setError("failed");
        setStatus("idle");
      };
      next.onstop = () => {
        release();
        window.clearTimeout(timer.current);
        if (recorder.current !== next) return;
        releaseMeter.current?.();
        releaseMeter.current = undefined;
        recorder.current = null;
        streamRef.current = null;
        setStatus("idle");
        if (discard.current) return;
        finalize(
          new Blob(chunks, { type: next.mimeType }),
          performance.now() - started,
        );
      };
      // An unplugged microphone still delivers what was captured.
      stream.getAudioTracks()[0]?.addEventListener("ended", () => stop());
      discard.current = false;
      recorder.current = next;
      // Safari's MP4 recorder can write broken files when sliced into
      // timed chunks, so it records one piece; the size is checked on stop.
      if (next.mimeType.startsWith("audio/mp4")) next.start();
      else next.start(250);
      if (onLevel && typeof AudioContext !== "undefined") {
        try {
          const context = new AudioContext();
          releaseMeter.current = () => void context.close().catch(() => {});
          const unobserve = observeAudioLevel(
            context,
            context.createMediaStreamSource(stream),
            onLevel,
          );
          releaseMeter.current = () => {
            unobserve();
            void context.close().catch(() => {});
          };
          void context.resume().catch(() => {});
        } catch {
          // The microphone still records when local metering is unavailable.
          releaseMeter.current?.();
          releaseMeter.current = undefined;
        }
      }
      debugEvent("recorder", {
        event: "recording_started",
        mime: next.mimeType,
      });
      setStatus("recording");
      timer.current = window.setTimeout(() => stop(), MAX_MS);
    } catch (reason) {
      release();
      recorder.current = null;
      streamRef.current = null;
      setError(describe(reason));
      debugEvent("recorder", { event: "error", error_code: describe(reason) });
      setStatus("idle");
    }
  }, [finalize, onLevel, stop]);

  useEffect(() => {
    // Release the microphone on tab switch, navigation or unmount.
    const cancel = () => stop(false);
    const hidden = () => document.hidden && cancel();
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", cancel);
    return () => {
      cancel();
      if (recorder.current) {
        recorder.current.onstop = null;
        recorder.current.ondataavailable = null;
        recorder.current.onerror = null;
        recorder.current = null;
      }
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", cancel);
    };
  }, [stop]);

  return { status, error, start, stop };
}
