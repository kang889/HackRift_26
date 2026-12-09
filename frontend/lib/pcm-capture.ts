// Microphone → 16 kHz mono WAV, via the same AudioWorklet as language detection.
// Used for answers where the browser's own recorder output is unreliable (Safari).
import { pcmWav } from "./adaptive-language.ts";

export type PcmCapture = {
  /** Stops capture and returns the recording as WAV. */
  finish(): Blob;
  /** Stops capture and discards it. */
  cancel(): void;
};

/** Input: live microphone stream, optional level callback | Action: collect
 * mono samples locally (nothing leaves the device here) | Output: capture handle. */
export async function startPcmCapture(
  stream: MediaStream,
  onLevel?: (level: number) => void,
): Promise<PcmCapture> {
  // Created after getUserMedia: Safari lets a capturing page start audio.
  const context = new AudioContext();
  const blocks: Float32Array[] = [];
  let node: AudioWorkletNode | undefined;
  let closed = false;

  function close() {
    if (closed) return;
    closed = true;
    if (node) {
      node.port.onmessage = null;
      node.disconnect();
    }
    onLevel?.(0);
    void context.close().catch(() => {});
  }

  try {
    await context.resume();
    await context.audioWorklet.addModule("/language-capture.js");
    node = new AudioWorkletNode(context, "language-capture");
    node.port.onmessage = (event: MessageEvent<Float32Array>) => {
      if (closed) return;
      blocks.push(event.data);
      if (onLevel) {
        let energy = 0;
        for (const sample of event.data) energy += sample * sample;
        onLevel(Math.min(1, 5 * Math.sqrt(energy / event.data.length)));
      }
    };
    const source = context.createMediaStreamSource(stream);
    // The worklet only runs when connected to an output; keep that silent.
    const mute = context.createGain();
    mute.gain.value = 0;
    source.connect(node);
    node.connect(mute);
    mute.connect(context.destination);
  } catch (error) {
    close();
    throw error;
  }

  return {
    finish() {
      const rate = context.sampleRate;
      close();
      let length = 0;
      for (const block of blocks) length += block.length;
      const joined = new Float32Array(length);
      let offset = 0;
      for (const block of blocks) {
        joined.set(block, offset);
        offset += block.length;
      }
      return pcmWav(joined, rate);
    },
    cancel: close,
  };
}
