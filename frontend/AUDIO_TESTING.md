# Connected frontend verification

## Current behavior

The homepage uses `components/Interview.tsx`, `components/PromptPlayer.tsx`,
`lib/use-recorder.ts` and `lib/http.ts`. Earlier files under `app/` are legacy
mock components. Do not use their old test results as evidence for the merged UI.

- Browser mock (`NEXT_PUBLIC_MOCK=1`): audio stays in the tab.
- Backend demo (mock=0, backend `DEMO_MODE=1`): audio is uploaded to FastAPI,
  but answers are simulated.
- Real mode: recordings reach R2 through FastAPI. Coordinate this test with R2;
  it uses external services/credits. Use fictional data only.
- Releasing Hold to talk sends the recording. There is no separate Submit button.
- Captures use supported WebM/Opus, MP4 or Ogg/Opus; 3,000,000-byte cap,
  300 ms minimum and 19.5-second auto-stop to stay under R2's 20-second limit.
  Language detection requires at least one second of speech.
- Proposed answers are not accepted until explicitly confirmed.
- Stop immediately cancels local recording/playback; the UI separately reports
  whether the backend acknowledged it. Failed acknowledgement can be retried.
- Recorded previews exist only in demo mode and are cleared on stop.
- In real mode, failed prompt audio leaves readable text and replay controls.
  Test-tone fallback is restricted to demo mode.

## Automated regression coverage

Run `npm.cmd test` in `frontend/`. Tests cover:

- Lost replies reusing the same request ID; distinct equal-size recordings using
  distinct IDs; definitive rejected requests releasing their retry key.
- Session-token authorization and abort signals for prompt downloads.
- Exact-revision draft confirmation, rejection, bounded clarification and skip.
- Long playback without an eight-second cutoff; stall watchdog, fetch timeout,
  cancellation during loading, late responses, and demo-only fallback.
- Proxy path/method allowlists, streamed body limits without Content-Length, and
  trusted server-secret/header forwarding.

Also run lint, typecheck and format:check. These are not real-device, real-service,
full screen-reader or end-to-end browser tests.

## Manual acceptance checklist (pending for this revision)

Checks completed during the gap-fix pass: 14 frontend regression tests, lint,
typecheck and formatting passed. The 20 existing mocked R1 API tests passed
outside the sandbox (the sandboxed TestClient run stalled). PowerShell launcher
syntax was parsed successfully, but its full process lifecycle was not run.
An in-app browser smoke test verified backend session creation, refresh recovery
to language selection, and server-acknowledged stop. No speech was uploaded in
that smoke test and no live AI run was performed.

Record browser/OS/device, mode, date, expected/actual result and evidence. Use
fictional answers. Test backend demo first; repeat key flows with R2's real service.

1. Create a session and manually choose each supported language. Check language
   revision/progress and verify English fallback is identified as such.
2. Hold to record for more than one second; release to upload. Check processing,
   proposed transcript/interpretation and confirmation. Confirm advances once.
3. Reject a draft; record again. Type a correction, then confirm its new revision.
   An old draft must never be confirmed by stale UI.
4. Exercise clarification, retry, unknown/skip/decline/unresolved. Check progression
   against the server rather than local guesses.
5. Refresh during pending confirmation and clarification. Check the exact prompt
   text/audio and current draft are restored. A temporary offline resume must
   preserve session credentials and offer retry.
6. Play a spoken question longer than eight seconds through completion.
   Play the confirmation prompt too. Recording must stay disabled during loading
   and playback, including stalls. Stop/replay and navigate away during fetch.
7. Force audio unavailability. In live mode, verify a readable error rather than a
   test tone. Reviewed multilingual spoken fallback assets remain outstanding.
8. Deny permission; test missing/busy/unplugged microphone and late permission
   grant/denial after cancellation. No stale request should restart recording.
9. Repeat hold/release, keyboard press/release and screen-reader click activation.
   Move focus away while held; switch tabs, stop the interview or refresh.
   Verify the microphone indicator turns off.
10. Record to auto-stop. Verify the result is below the backend duration limit.
    Controlled fake-media tests are still needed for empty/oversized final chunks.
    Silence is a nonempty audio file and is separately rejected by the backend.
11. Stop while a request is in flight. Confirm local stop is immediate, the
    backend acknowledgement is honest, retry works offline-to-online, and late
    answers cannot move the stopped screen.
12. Test 401/409/413/422/429/503, lost replies, timeout and repeated clicks.
    No duplicate advance or falsely displayed save.
13. Android Chrome and iPhone Safari: HTTPS, autoplay restrictions, microphone,
    replay, mobile data/Wi-Fi, refresh and foreground/background transitions.
14. Keyboard-only and screen-reader pass: labels, visible focus, status/error
    announcements, focus after navigation/correction, reduced motion and mascot
    failure. Check 320/375px, landscape, long Tamil/Bengali strings and 200% zoom.
15. Production: test the hosted frontend/backend from a second device with the
    laptop off. No credentials should appear in the browser bundle or responses.

## Remaining dependencies

R1/R3: public-contract review and integrated session/idempotency tests.
R2: live AI, audio preprocessing and TTS evidence for actual browser recordings.
R4: final visual review and mascot/accessibility sign-off.
R5: reviewed prompts/translations, spoken fallback assets and production storage.
The seven language choices do not establish seven-language conversational quality.
