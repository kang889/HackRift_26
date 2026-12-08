# Bengali, Tagalog and Indonesian app integration check

8 December 2026. Existing pinned Whisper/Azure Translator/Qwen/Azure TTS service;
no new models, architecture change or deployment. The local questionnaire now
includes the existing unreviewed draft text for all five questions, clarifications
and session messages in all seven languages. Existing wording is preserved and
`reviewed` remains `false`. Use fictional cases only.

Confirmation is built from the English interpretation and translated in full.
This prevents a native template containing English field labels/values from being
labelled as native speech. Translator failure keeps the English label. The page
now offers **Play confirmation** as well as question playback. The audio startup
timeout no longer cuts off legitimate spoken messages after eight seconds.

## Actual live results

Three existing synthetic TTS fixtures were checksum-verified and sent through
the localhost Next.js proxy, FastAPI and the existing cloud service. These are
reused development samples, **not** real-speaker or unseen accuracy evaluation.
Each sample means: **left wrist pain started three days ago; no cough**.

| Language   | Native question MP3             | Model/translation result                                                                                                                                | Native confirmation MP3                                                         |
| ---------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Bengali    | HTTP 200, 21,024 bytes, 2.591 s | **FAIL meaning:** English translation said “Three days ago, I started coughing and I started coughing”; Qwen proposed `coughing`.                       | HTTP 200, 34,272 bytes, 2.013 s; spoke the incorrect provisional interpretation |
| Tagalog    | HTTP 200, 18,576 bytes, 2.181 s | Expected left wrist, three days and no cough preserved in transcript/translation; main-concern field `left wrist hurt`.                                 | HTTP 200, 40,752 bytes, 2.394 s                                                 |
| Indonesian | HTTP 200, 20,736 bytes, 3.892 s | Expected left wrist, three days and cough negation preserved in transcript/translation; main-concern field `left wrist started hurting three days ago`. | HTTP 200, 56,160 bytes, 3.461 s                                                 |

All three answer requests returned HTTP 200 and `pending_confirmation`, with
progress **0/5**. **No interpretation was confirmed or saved as a confirmed fact.**
All three fictional sessions were stopped. Audio durations above are request
latencies, not playback durations. MP3 signatures, content types and nonempty
bytes were checked; fluent-speaker listening review was not performed.
Afterward, the GPU worker's control-plane statistics reported zero runners,
zero running inputs and zero backlog. Localhost and the CPU gateway remain
available for manual testing; no GPU container was left running by this check.

Answer request latency was **22.973 s Bengali**, **12.221 s Tagalog**, and
**13.216 s Indonesian**. Confirmation starts the existing GPU warm-up, so these
are observed full public request times, not isolated warm-model measurements.
These results do not meet a three-second response target.

The Bengali source transcript contains recognition errors, including distorted
wrist/pain words and a misspelled negation. The English stage then loses the
pain/location and reverses the cough meaning. Qwen extracts the incorrect English
input. The observed transcript-to-translation error is clear; this check does not
isolate every contribution from ASR, synthetic pronunciation and translation.
Connecting question wording **does not fix Bengali medical understanding**.
Reject or correct a wrong interpretation; patient confirmation is mandatory.

The existing service supports processing all three languages. Native playback and
conversation wiring pass; general medical accuracy is unproven and the Bengali
case fails. Do not describe this as all-language accuracy passing.

## Verification and artifacts

- 182 backend tests passed; four PostgreSQL tests skipped without a test database.
- 20 frontend tests passed; TypeScript, ESLint and Ruff passed.
- Runtime catalog coverage tests ensure every active question, clarification and
  session message has all seven languages while retaining draft status.
- New public-route tests check requested-language inference, native question and
  confirmation audio routing, full-interpretation translation, English fallback
  on translation failure, and zero progress before patient confirmation.
- Ignored local evidence: `.cache/local-run/three-language-results.json` and six
  MP3 files in `.cache/local-run/three-language-audio/`.

Refresh localhost and **start a new session** to replace any English prompt
already stored in an older session. No credentials, weights or recordings were
added to tracked files by this change.
