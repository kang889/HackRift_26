// Pure capture/probe controller; no browser permissions, persistence or UI.
export type LanguageGuess = {
  language: string | null;
  needs_manual_selection?: boolean;
};
export const SPEECH_TARGETS = [1.2, 2.4, 4.2] as const;
export const CAPTURE_SECONDS = 8;

export function pcmWav(samples: Float32Array, sampleRate: number): Blob {
  const count = Math.floor((samples.length * 16000) / sampleRate);
  const buffer = new ArrayBuffer(44 + count * 2);
  const view = new DataView(buffer);
  const text = (at: number, value: string) => {
    for (let i = 0; i < value.length; i++)
      view.setUint8(at + i, value.charCodeAt(i));
  };
  text(0, "RIFF");
  view.setUint32(4, 36 + count * 2, true);
  text(8, "WAVEfmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, 16000, true);
  view.setUint32(28, 32000, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, count * 2, true);
  for (let i = 0; i < count; i++) {
    // Average the source interval rather than dropping high-rate samples.
    const from = Math.floor((i * sampleRate) / 16000);
    const to = Math.max(from + 1, Math.floor(((i + 1) * sampleRate) / 16000));
    let sum = 0;
    for (let j = from; j < to && j < samples.length; j++) sum += samples[j];
    const value = Math.max(-1, Math.min(1, sum / (to - from)));
    view.setInt16(
      44 + i * 2,
      Math.round(value * (value < 0 ? 32768 : 32767)),
      true,
    );
  }
  return new Blob([buffer], { type: "audio/wav" });
}

type Options<T extends LanguageGuess> = {
  sampleRate: number;
  detect: (audio: Blob) => Promise<T>;
  onResult: (result: T) => void;
  onChecking: (checking: boolean) => void;
  onUncertain: () => void;
  onError: (code: "short" | "failed") => void;
};

export class AdaptiveLanguageCapture<T extends LanguageGuess> {
  private chunks: Float32Array[] = [];
  private length = 0;
  private speech = 0;
  private first = -1;
  private last = 0;
  private probes = 0;
  private inFlight = false;
  private released = false;
  private done = false;
  private testedSpeech = 0;
  private latest: T | undefined;

  private options: Options<T>;
  constructor(options: Options<T>) {
    this.options = options;
  }

  append(input: Float32Array) {
    if (this.done || this.released) return;
    const rate = this.options.sampleRate;
    const block = input.slice(
      0,
      Math.max(0, CAPTURE_SECONDS * rate - this.length),
    );
    let power = 0;
    for (const value of block) power += value * value;
    // Energy gate only: background sound can also pass it. Server rechecks audio.
    if (block.length && power / block.length >= 10 ** (-45 / 10)) {
      if (this.first < 0) this.first = this.length;
      this.last = this.length + block.length;
      this.speech += block.length / rate;
    }
    this.chunks.push(block);
    this.length += block.length;
    if (this.length >= CAPTURE_SECONDS * rate) this.release();
    else this.probe();
  }

  release() {
    if (this.done) return;
    this.released = true;
    this.probe();
  }

  cancel() {
    this.done = true;
    this.chunks = [];
    this.options.onChecking(false);
  }

  private finish(result?: T) {
    if (this.done) return;
    this.done = true;
    this.chunks = [];
    this.options.onChecking(false);
    if (result) this.options.onResult(result);
    else this.options.onError("short");
  }

  private async probe() {
    if (this.done || this.inFlight) return;
    if (this.probes >= SPEECH_TARGETS.length) {
      if (this.released) this.finish(this.latest);
      return;
    }
    if (!this.released && this.speech < SPEECH_TARGETS[this.probes]) return;
    // No duplicate request when released while the same audio was being tested.
    if (this.released && this.latest && this.speech - this.testedSpeech < 0.4) {
      this.finish(this.latest);
      return;
    }
    const rate = this.options.sampleRate;
    const from = Math.max(0, this.first - Math.round(rate * 0.1));
    const to = Math.min(this.length, this.last + Math.round(rate * 0.1));
    if (this.first < 0 || to - from < rate) {
      if (this.released) this.finish(this.latest);
      return;
    }
    const joined = new Float32Array(this.length);
    let offset = 0;
    for (const chunk of this.chunks) {
      joined.set(chunk, offset);
      offset += chunk.length;
    }
    const audio = pcmWav(joined.subarray(from, to), rate);
    this.testedSpeech = this.speech;
    this.probes++;
    this.inFlight = true;
    this.options.onChecking(true);
    try {
      const result = await this.options.detect(audio);
      if (this.done) return;
      this.latest = result;
      if (result.language && !result.needs_manual_selection)
        this.finish(result);
      else if (this.probes >= SPEECH_TARGETS.length) this.finish(result);
      else {
        if (!this.released) this.options.onUncertain();
      }
    } catch (reason) {
      if (!this.done) {
        this.done = true;
        this.chunks = [];
        this.options.onChecking(false);
        this.options.onError(
          reason &&
            typeof reason === "object" &&
            "status" in reason &&
            reason.status === 422
            ? "short"
            : "failed",
        );
      }
    } finally {
      this.inFlight = false;
      if (!this.done) {
        this.options.onChecking(false);
        this.probe();
      }
    }
  }
}
