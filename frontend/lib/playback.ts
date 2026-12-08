// Pure lifecycle controller: injected media/timers make races testable without a mic.
export type PlaybackState = "idle" | "loading" | "playing" | "failed";
export type Media = {
  play(): Promise<void>;
  pause(): void;
  onended: ((event: Event) => unknown) | null;
  onerror: ((event: Event) => unknown) | null;
  onplaying: ((event: Event) => unknown) | null;
  onwaiting: ((event: Event) => unknown) | null;
};
export function createPlayback(deps: {
  create: (blob: Blob) => { media: Media; dispose: () => void };
  schedule: (callback: () => void, ms: number) => () => void;
  change: (state: PlaybackState, fallback: boolean) => void;
}) {
  let generation = 0;
  let dispose: (() => void) | undefined;
  let cancelTimer: (() => void) | undefined;
  let controller: AbortController | undefined;
  function clear() {
    generation++;
    cancelTimer?.();
    cancelTimer = undefined;
    controller?.abort();
    controller = undefined;
    dispose?.();
    dispose = undefined;
  }
  function stop() {
    clear();
    deps.change("idle", false);
  }
  async function start(
    load: (signal: AbortSignal) => Promise<Blob>,
    fallback?: () => Promise<Blob>,
    isFallback = false,
  ) {
    clear();
    const mine = generation;
    controller = new AbortController();
    const signal = controller.signal;
    let failed = false;
    const fail = () => {
      if (mine !== generation || failed) return;
      failed = true;
      if (fallback) void start(() => fallback(), undefined, true);
      else {
        clear();
        deps.change("failed", false);
      }
    };
    const watch = (ms: number) => {
      cancelTimer?.();
      cancelTimer = deps.schedule(fail, ms);
    };
    deps.change("loading", isFallback);
    // Bounds the fetch too; after successful playback only stalls are timed.
    watch(170_000);
    try {
      const blob = await load(signal);
      if (mine !== generation) return;
      const created = deps.create(blob);
      dispose = created.dispose;
      const media = created.media;
      const playing = () => {
        if (mine !== generation) return;
        cancelTimer?.();
        cancelTimer = undefined;
        deps.change("playing", isFallback);
      };
      media.onended = () => {
        if (mine === generation) stop();
      };
      media.onerror = fail;
      media.onplaying = playing;
      media.onwaiting = () => {
        if (mine === generation) watch(15_000);
      };
      watch(15_000);
      await media.play();
      if (mine === generation) playing();
    } catch {
      fail();
    }
  }
  return { start, stop };
}
