import { observeAudioLevel } from "./audio-level.ts";
import type { Media } from "./playback.ts";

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
