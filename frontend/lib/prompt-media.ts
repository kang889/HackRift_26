import { observeAudioLevel } from "./audio-level.ts";
import { setAudioSession } from "./audio-session.ts";
import type { Media } from "./playback.ts";

/** Input: context, time limit | Action: try to resume it; Safari may never
 * settle the promise | Output: resolves once resumed or after the limit. */
function resumeWithin(context: AudioContext, ms: number) {
  return Promise.race([
    context.resume().catch(() => {}),
    new Promise<void>((done) => setTimeout(done, ms)),
  ]);
}

// The context is unlocked by the Start gesture, so later turns can play after
// their network request completes. Keep native playback for other browsers.
export function createPromptMedia(
  blob: Blob,
  context: AudioContext | null,
  onLevel: (level: number) => void,
): { media: Media; dispose: () => void } {
  let disposed = false;
  let node: AudioBufferSourceNode | undefined;
  let started = false;
  let unobserve: (() => void) | undefined;
  let native: HTMLAudioElement | undefined;
  let url: string | undefined;

  function dispose() {
    if (disposed) return;
    disposed = true;
    if (node) {
      node.onended = null;
      if (started) node.stop();
      unobserve?.();
      node.disconnect();
    }
    if (native) {
      native.onended =
        native.onerror =
        native.onplaying =
        native.onwaiting =
          null;
      native.pause();
      native.removeAttribute("src");
      native.load();
    }
    if (url) URL.revokeObjectURL(url);
  }

  const media: Media = {
    onended: null,
    onerror: null,
    onplaying: null,
    onwaiting: null,
    pause: dispose,
    async play() {
      // Speaker output, not the earpiece, even right after recording (Safari).
      setAudioSession("playback");
      // Safari suspends or "interrupts" the context while the microphone runs.
      // A context first started by a tap may resume without a new tap.
      if (
        context &&
        context.state !== "running" &&
        context.state !== "closed"
      ) {
        await resumeWithin(context, 1500);
      }
      let buffer: AudioBuffer | undefined;
      if (context?.state === "running") {
        try {
          buffer = await context.decodeAudioData(await blob.arrayBuffer());
        } catch {
          // A browser may support a format in the native player only.
        }
      }
      if (disposed) return;
      if (context && buffer && context.state === "running") {
        node = context.createBufferSource();
        node.buffer = buffer;
        node.connect(context.destination);
        node.onended = (event) => media.onended?.(event);
        node.start();
        started = true;
        try {
          unobserve = observeAudioLevel(context, node, onLevel);
        } catch {
          // The decorative meter must never interrupt spoken audio.
        }
        return;
      }
      url = URL.createObjectURL(blob);
      native = new Audio(url);
      native.onended = (event) => media.onended?.(event);
      native.onerror = (event) => {
        if (event instanceof Event) media.onerror?.(event);
      };
      native.onplaying = (event) => media.onplaying?.(event);
      native.onwaiting = (event) => media.onwaiting?.(event);
      await native.play();
    },
  };
  return { media, dispose };
}
