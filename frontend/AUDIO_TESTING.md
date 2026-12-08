# Audio development checks

The interview is still a mock. Recordings stay in memory and are never uploaded.
The prompt player uses a quiet, generated two-second WAV test tone, not spoken
medical questions. The fallback tone is also a test fixture.

## Checks observed in the in-app browser

- Consent and language confirmation lead to the interview.
- Playing the primary test sound disables Start recording.
- Playback completion re-enables Start recording.
- Under the audio player's Demo controls, simulating primary failure plays the
  fallback sound and keeps recording disabled.
- While microphone permission is pending, prompt playback is disabled.
- Cancel / discard cancels the pending UI operation and restores the controls.
- Tamil labels, notices, and buttons wrap at a 375-pixel portrait viewport.
- Keyboard Tab moves from discard to the next action. Screen headings receive
  focus after navigation.

This does not establish real microphone or iPhone Safari compatibility.
Translations remain drafts requiring fluent-speaker review.

## Remaining device checks

Use fictional speech. Run on localhost or HTTPS; plain HTTP over a LAN may not
allow microphone access. Record browser, OS, device, and result for each check.

1. Allow permission, record a short answer, stop and replay. Confirm the browser's
   microphone indicator turns off and the preview is audible.
2. Deny permission. Confirm a localized error appears and sample answers still work.
3. Test without a microphone and with a microphone unavailable to the browser.
4. Leave the permission prompt pending, cancel the operation, and then grant
   permission. Confirm a late grant does not begin recording.
5. Repeat start/stop/discard several times. Confirm no previous preview continues.
6. Record for 20 seconds. Confirm capture automatically stops and preview works.
7. Validate a result above 3,000,000 bytes is discarded, including a large final
   chunk. This needs a controlled browser-media test fixture; ordinary short speech
   may not reach the limit.
8. Validate an empty result shows an error using a controlled media fixture.
   Silence is not necessarily an empty file.
9. While recording, leave the question, change language, stop the interview,
   hide the tab, or refresh. Confirm the microphone is released.
10. Start a recording preview, then play the prompt. Confirm the preview pauses.
    While a prompt plays, verify recording stays disabled. Stop/replay repeatedly.
11. Navigate away during prompt playback. Confirm it stops immediately.
12. Check replay after autoplay denial and with audio unavailable. The question
    text and sample-answer flow must remain usable.
13. Test each language at 320/375-pixel widths, landscape, and 200% text zoom.
    Check visible keyboard focus, accessible names and status/error announcements
    using a screen reader. A full screen-reader audit is still pending.

## Integration still required

- R1: authenticated prompt fetch contract, session ownership, API errors.
- R2: accepted WebM/Opus and MP4 MIME types, duration/size limits, preprocessing test.
- R2/R5: reviewed spoken MP3 prompts and matching fallback audio.
- Replace the test tones with actual prompt/fallback sources when agreed.
  No authenticated audio endpoint has been implemented by this UI change.

## Source organization

- `page.tsx`: mock interview screen flow.
- `recorder.tsx`: microphone lifecycle, local preview, and audio turn-taking.
- `prompt-player.tsx`: gesture-triggered playback, replay, fallback, cleanup.
- `audio-copy.ts`: four-language recording/playback labels and error messages.
- `sample-audio.ts`: self-contained WAV test sound.
- `button.tsx`: shared button sizing, wrapping, disabled and focus styles.
