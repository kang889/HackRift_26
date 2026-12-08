"use client";

// Demo-only: replay a recording and say whether the microphone heard anything.
import { useEffect, useRef, useState } from "react";

// Roughly -34 dBFS peak; quieter than this is silence or the wrong microphone.
const SILENT_PEAK = 0.02;

export function ClipCheck({ audio }: { audio: Blob }) {
  const player = useRef<HTMLAudioElement>(null);
  const [result, setResult] = useState("Checking your recording…");

  useEffect(() => {
    const url = URL.createObjectURL(audio);
    if (player.current) player.current.src = url;
    return () => URL.revokeObjectURL(url);
  }, [audio]);

  useEffect(() => {
    let current = true;
    const context = new AudioContext();
    audio
      .arrayBuffer()
      .then((data) => context.decodeAudioData(data))
      .then((sound) => {
        let peak = 0;
        for (const sample of sound.getChannelData(0)) {
          peak = Math.max(peak, Math.abs(sample));
        }
        const length = `${sound.duration.toFixed(1)} s recorded.`;
        if (current) {
          setResult(
            peak < SILENT_PEAK
              ? `${length} It is silent: check which microphone your browser is using.`
              : `${length} Your microphone picked up sound.`,
          );
        }
      })
      .catch(() => current && setResult("This recording could not be read."))
      .finally(() => context.close());
    return () => {
      current = false;
    };
  }, [audio]);

  return (
    <div className="mt-3">
      <p role="status" className="text-sm">
        {result}
      </p>
      <audio
        className="mt-1 w-full"
        controls
        ref={player}
        // MediaRecorder files have no duration; seeking far makes it appear.
        onLoadedMetadata={(event) => {
          const player = event.currentTarget;
          if (player.duration !== Infinity) return;
          player.ontimeupdate = () => {
            player.ontimeupdate = null;
            player.currentTime = 0;
          };
          player.currentTime = 1e9;
        }}
      />
    </div>
  );
}
