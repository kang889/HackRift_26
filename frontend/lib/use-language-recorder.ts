"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { AdaptiveLanguageCapture, CAPTURE_SECONDS } from "./adaptive-language";
import { setAudioSession } from "./audio-session";
import { debugEvent } from "./debug";
import type { Api } from "./types";
import type { RecorderError, RecorderStatus } from "./use-recorder";

type Detection = Awaited<ReturnType<Api["detectLanguage"]>>;

export function useLanguageRecorder(
  detect: (audio: Blob) => Promise<Detection>,
  onResult: (result: Detection) => void,
  onLevel?: (level: number) => void,
) {
  const [status, setStatus] = useState<RecorderStatus>("idle");
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState<RecorderError | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const callbacks = useRef({ detect, onResult });
  const attempt = useRef(0);
  const starting = useRef(false);
  const active = useRef<AdaptiveLanguageCapture<Detection> | null>(null);
  const cleanup = useRef<() => void>(() => {});
  useEffect(() => {
    callbacks.current = { detect, onResult };
  }, [detect, onResult]);

  const stop = useCallback((keep = true) => {
    debugEvent("recorder", { event: keep ? "stop_requested" : "discarded" });
    cleanup.current();
    setStatus("idle");
    setHint(null);
    if (keep && active.current) active.current.release();
    else {
      attempt.current++;
      starting.current = false;
      active.current?.cancel();
      active.current = null;
      setChecking(false);
      setHint(null);
    }
  }, []);

  const start = useCallback(async () => {
    // No parallel permission requests or captures, including while finalizing.
    if (active.current || starting.current) return;
    starting.current = true;
    const mine = ++attempt.current;
    setError(null);
    setHint(null);
    setStatus("starting");
    debugEvent("recorder", { event: "start_requested" });
    let context: AudioContext | undefined;
    let stream: MediaStream | undefined;
    let node: AudioWorkletNode | undefined;
    let timer: number | undefined;
    let released = false;
    const release = () => {
      released = true;
      window.clearTimeout(timer);
      if (node) {
        node.port.onmessage = null;
        node.disconnect();
      }
      stream?.getTracks().forEach((track) => track.stop());
      onLevel?.(0);
      if (context && context.state !== "closed")
        void context.close().catch(() => {});
      setAudioSession("playback");
    };
    cleanup.current = release;
    try {
      if (!navigator.mediaDevices || typeof AudioWorkletNode === "undefined") {
        throw new DOMException("", "NotSupportedError");
      }
      // Safari: declare recording first, and open the microphone before the
      // AudioContext. A context made earlier keeps the pre-capture hardware
      // rate and can receive silence; while capturing, Safari lets it start.
      setAudioSession("play-and-record");
      stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      if (mine !== attempt.current || released) {
        release();
        return;
      }
      context = new AudioContext();
      await context.resume();
      await context.audioWorklet.addModule("/language-capture.js");
      if (mine !== attempt.current || released) {
        release();
        return;
      }
      const capture = new AdaptiveLanguageCapture<Detection>({
        sampleRate: context.sampleRate,
        detect: (audio) => {
          debugEvent("recorder", {
            event: "clip_ready",
            bytes: audio.size,
            mime: audio.type,
            duration_ms: ((audio.size - 44) / 32000) * 1000,
          });
          return callbacks.current.detect(audio);
        },
        onChecking: (value) => {
          if (mine === attempt.current) setChecking(value);
        },
        onUncertain: () =>
          setHint(
            "Still unsure. Keep speaking a little longer, or release to choose your language.",
          ),
        onResult: (result) => {
          if (mine !== attempt.current) return;
          release();
          active.current = null;
          setStatus("idle");
          setHint(null);
          callbacks.current.onResult(result);
        },
        onError: (code) => {
          if (mine !== attempt.current) return;
          release();
          active.current = null;
          setStatus("idle");
          setChecking(false);
          setHint(null);
          setError(code);
          debugEvent("recorder", { event: "error", error_code: code });
        },
      });
      active.current = capture;
      node = new AudioWorkletNode(context, "language-capture");
      node.port.onmessage = (event: MessageEvent<Float32Array>) => {
        if (mine !== attempt.current) return;
        if (onLevel) {
          let energy = 0;
          for (const sample of event.data) energy += sample * sample;
          onLevel(Math.min(1, 5 * Math.sqrt(energy / event.data.length)));
        }
        capture.append(event.data);
      };
      const source = context.createMediaStreamSource(stream);
      const mute = context.createGain();
      mute.gain.value = 0;
      source.connect(node);
      node.connect(mute);
      mute.connect(context.destination);
      node.onprocessorerror = () => {
        if (mine !== attempt.current) return;
        capture.cancel();
        release();
        active.current = null;
        setStatus("idle");
        setError("failed");
        debugEvent("recorder", {
          event: "error",
          error_code: "audio_capture_failed",
        });
      };
      stream.getAudioTracks()[0]?.addEventListener("ended", () => stop());
      timer = window.setTimeout(() => stop(), CAPTURE_SECONDS * 1000);
      setStatus("recording");
      debugEvent("recorder", { event: "recording_started", mime: "audio/wav" });
    } catch (reason) {
      release();
      if (mine !== attempt.current) return;
      active.current?.cancel();
      active.current = null;
      setChecking(false);
      const name = reason instanceof DOMException ? reason.name : "";
      const code =
        name === "NotAllowedError"
          ? "denied"
          : name === "NotFoundError"
            ? "missing"
            : name === "NotSupportedError"
              ? "unsupported"
              : "failed";
      setError(code);
      setStatus("idle");
      debugEvent("recorder", { event: "error", error_code: code });
    } finally {
      if (mine === attempt.current) starting.current = false;
    }
  }, [onLevel, stop]);

  useEffect(() => {
    const cancel = () => stop(false);
    const hidden = () => {
      if (document.hidden) cancel();
    };
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", cancel);
    return () => {
      cancel();
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", cancel);
    };
  }, [stop]);
  return { status, checking, error, hint, start, stop };
}
