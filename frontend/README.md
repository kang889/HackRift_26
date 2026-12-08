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

Legacy mock components under `app/` remain for reference and are not wired into
the homepage. Do not mistake their local-only audio notices or old test results
for current connected behavior.
