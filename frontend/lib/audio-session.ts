// Safari 16.4+ (iOS and macOS) exposes navigator.audioSession. Without it, iOS
// treats Web Audio as ambient sound: muted by the silent switch, and routed to
// the quiet earpiece after the microphone was used. Other browsers lack it.
type AudioSessionType = "auto" | "playback" | "play-and-record";

/** Input: session type | Action: tell Safari how the page uses audio |
 * Output: true when the browser accepted it, false where unsupported. */
export function setAudioSession(type: AudioSessionType): boolean {
  if (typeof navigator === "undefined") return false;
  const session = (navigator as Navigator & { audioSession?: { type: string } })
    .audioSession;
  if (!session) return false;
  try {
    if (session.type !== type) session.type = type;
    return true;
  } catch {
    return false;
  }
}
