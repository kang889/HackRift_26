// Prefetches spoken prompts so tapping Play does not wait for TTS (~6 s cold path).
// Prompt IDs are server-generated UUIDs, so a cached blob can never be another
// prompt's audio.
type Loader = (promptId: string) => Promise<Blob>;

const KEEP = 4;

// Input: loader | Action: per-prompt shared fetch, bounded | Output: cache.
export function createPromptAudioCache(load: Loader) {
  const entries = new Map<string, Promise<Blob>>();

  // Input: prompt ID | Action: start (or reuse) its fetch | Output: blob promise.
  function fetchOnce(promptId: string) {
    let entry = entries.get(promptId);
    if (!entry) {
      entry = load(promptId);
      entries.set(promptId, entry);
      // A failure is not cached: the next Play retries for real.
      entry.catch(() => {
        if (entries.get(promptId) === entry) entries.delete(promptId);
      });
      while (entries.size > KEEP) {
        entries.delete(entries.keys().next().value!);
      }
    }
    return entry;
  }

  return {
    // Input: prompt ID | Action: warm the cache, ignore errors | Output: none.
    prefetch(promptId: string) {
      if (promptId) fetchOnce(promptId).catch(() => {});
    },
    // Input: prompt ID + abort signal | Action: cached or fresh load | Output: blob.
    get(promptId: string, signal?: AbortSignal): Promise<Blob> {
      const entry = fetchOnce(promptId);
      if (!signal) return entry;
      // Aborting stops this playback only, never the shared fetch.
      return new Promise<Blob>((resolve, reject) => {
        const abort = () => reject(new DOMException("Aborted", "AbortError"));
        if (signal.aborted) return abort();
        signal.addEventListener("abort", abort, { once: true });
        entry
          .then(resolve, reject)
          .finally(() => signal.removeEventListener("abort", abort));
      });
    },
  };
}
