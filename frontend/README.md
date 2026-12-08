# Lantern frontend

See the [root README](../README.md) for current setup, operating modes and deployment.
This is the connected patient interview, not the original Next.js starter.

- Entry: `app/page.tsx` → `components/Interview.tsx`.
- HTTP client and proxy: `lib/http.ts`, `app/api/voice/[...path]/route.ts`.
- Recording/playback: `lib/use-recorder.ts`, `lib/playback.ts`,
  `components/HoldToTalk.tsx`, `components/PromptPlayer.tsx`.
- Draft translations: `lib/audio-copy.ts`.
- Mascot/design: `components/mascot/`, [DESIGN.md](DESIGN.md).
- Acceptance checks: [AUDIO_TESTING.md](AUDIO_TESTING.md).

```powershell
npm.cmd ci
npm.cmd run dev
```

The default client calls FastAPI through the proxy. For a browser-only mock,
set `NEXT_PUBLIC_MOCK=1` and `NEXT_PUBLIC_DEMO=1` before starting.
For backend demo or real AI, follow the root README so the UI labels match
backend behavior. Microphones need localhost or HTTPS.

```powershell
npm.cmd test
npm.cmd run lint
npm.cmd run typecheck
npm.cmd run format:check
```

## Live developer debug panel

In local development, click **Debug** in the bottom-right corner. The panel shows
recording and playback events, requests in progress, HTTP status and elapsed time,
language-detection labels and scores, and interview state changes. Internal model
stages are not streamed; a pending request does not identify which model is running.

**Copy trace** copies the latest 200 events for troubleshooting; **Clear** resets
them. History lives only in the current tab's memory and resets on refresh. The
trace excludes credentials, session identifiers, audio, transcripts and answer
values. It makes no additional backend or model requests.

The panel is hidden in production builds unless `NEXT_PUBLIC_DEBUG_PANEL=1` is set
at build time. Keep it disabled for patient-facing deployments.

## Short-phrase language detection

At **Choose your language**, hold to talk and say a short phrase. The app first
tries after about 1.2 seconds of active sound, then collects longer samples only
if uncertain. You can release whenever you finish. Every suggestion needs a tap
to confirm; uncertain supported guesses are labelled as possible languages.
Manual language selection is always available.

Capture requires microphone permission and AudioWorklet support on localhost or
HTTPS. It is capped at eight seconds and three serialized CPU detection requests.
The energy gate reduces silence but cannot distinguish all noise from speech.
Two-second synthetic checks passed for all seven languages; real-speaker accuracy
and reliable one-second detection are not established. See the
[implementation and smoke results](../backend/deploy/modal/LANGUAGE_DETECTION.md).

Legacy mock components under `app/` remain for reference and are not wired into
the homepage. Do not mistake their local-only audio notices or old test results
for current connected behavior.
