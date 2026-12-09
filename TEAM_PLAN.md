# TEAM_PLAN.md — Patient-Confirmed Multilingual Voice Interviewer

**Team:** 5 members | **Duration:** 5-day hackathon | **Specification:** `BUILD.md` (checkout: `BUILD (5).md`).
**Final direction, 8 December 2026:** SpeechBrain CPU → confirmed language → Whisper Large V3 FP16 → Azure Translator → Qwen3-4B-Instruct-2507 Q8 provisional extraction → deterministic Python validation/clarification → native-language patient confirmation/correction → confirmed save → deterministic Python summary → paramedic review. Azure TTS, Modal L4, FastAPI, Supabase and Next.js remain. Qwen8B and MERaLiON are inactive historical experiments; preserve their cached weights/results/code. Model selection is closed.

**R2-03 closed: experiment completed, autonomous quality gate failed.** R2-03C fresh synthetic results: translation 32/49, validated pipeline 13/49, processing median/P95 4.28/6.67 s; no medical validation. Patient confirmation is mandatory and is not clinical verification. Existing R2-01/R2-02 infrastructure is reused. R2-04, R2-05 and R2-06 are ready for review. **R2-07: a standalone authenticated internal AI service is deployed for teammate integration; start from `R2_INTEGRATION.md`.** R2-08/R2-09 remain future work; no model downloads, model search or public production deployment.

## Final workflow and cross-role agreement

Ask/display/TTS → record → native transcript → English translation → provisional structured interpretation → Python completeness/validation → at most one reviewed clarification if needed → display/speak native interpretation → **confirm / reject / correct / unsure / skip / decline / unresolved** → atomic confirmed save and next question. Never save an AI interpretation as patient-confirmed automatically. Reject/correction retains the question and creates a new unconfirmed revision. Confirmation binds exact pending ID/revision; stale decisions fail. Touch controls and manual input are reliable fallbacks. Do not repeat questions explicitly unknown/declined.

Keep native transcript, English translation, AI draft, patient-confirmed answer and paramedic verification separate. Distinguish medicine class/form, specific name, dose, frequency and uncertainty. Explicit negatives, unknown, missing, declined and skipped/not-asked remain distinct. Critical medication/allergy information needs paramedic verification. Summaries use Python only and label confirmed, unconfirmed, unresolved and clinically verified states honestly.

Seven-language target: English, Mandarin, Malay, Tamil, Bengali, Tagalog, Indonesian. Reviewed questions, clarification/confirmation labels and manual fallbacks are required; API/model support alone does not establish reliable conversational support. Evaluate each language during integration; disclose unreviewed and untested paths.

| Role (unchanged allocation) | New confirmation responsibilities |
| --- | --- |
| R1 Backend | Pending/revision state, authorized decision endpoints, deterministic progression, CAS/idempotent atomic confirmed saves, reconnect and bounded clarification |
| R2 AI/cloud | Bounded audio and CPU LID now; later chosen transcription/translation/provisional-extraction adapters and TTS; never autonomously save or advance |
| R3 Frontend | Transcript/interpretation display, labelled touch decisions, voice/manual correction, pending revision IDs, safe retries and recovery |
| R4 Mascot/design | Honest provisional/confirmation/correction visuals and accessible controls; no implied clinical verification |
| R5 Questionnaire/data/dashboard | Reviewed seven-language templates and separated fields; additive confirmation/verification storage, deterministic summary, review dashboard |

Existing checkpoint IDs, role ownership, priorities and work-stealing rules are preserved. Descriptions/dependencies below are revised for the final workflow. BUILD section 7 documents additive contracts; no teammate implementation files are changed by this revision. R2-04 evidence/remaining integration dependencies: `backend/deploy/modal/R2_04_SETUP.md`.

## 1. Product objective

Build a mobile-friendly voice interviewer that helps paramedics collect patient-reported medical histories in the patient's preferred language, before or during an encounter when clinically appropriate.

A patient opens the website, speaks naturally, confirms the detected language, and interacts with a friendly animated mascot. The bot asks the medical questionnaire aloud while displaying the same question in text. The patient answers verbally. If an answer lacks required detail, the bot asks at most one relevant reviewed clarification, then presents the interpreted meaning in the patient's language for confirmation/correction. Only an explicit patient decision can save eligible confirmed information or an explicit skipped/declined/unresolved state. A paramedic can review the structured history and final English summary.

**Target languages:** English, Mandarin, Malay, Tamil, Bengali, Tagalog, Indonesian; reviewed and integration-tested support must be disclosed per language. Dialects, model fine-tuning, unrestricted conversation and full-duplex streaming are out of scope. This is an information collection aid, not a diagnostic, triage or treatment system. It must never delay urgent medical assistance.

### Final architecture

See BUILD sections 2–3 for the final diagram and exact confirmation flow. SpeechBrain suggests language, Whisper transcribes, Azure translates in both directions, Qwen4B proposes fields, Python validates/selects reviewed clarification and summary templates, Azure speaks, and the patient confirms the exact pending interpretation before it becomes patient-confirmed. Supabase preserves independent paramedic verification. No active MERaLiON/8B, unrestricted generated follow-ups or LLM summaries.

## 2. Role allocation and shared checkpoint system

| Role | Default owner | Main responsibility | Estimated relative workload |
|---|---|---|---|
| R1 | Member 1: Technical Lead / Backend | FastAPI, survey engine, integration, session security | High |
| R2 | Member 2: AI / Cloud Engineer | Speech models, Azure TTS, Modal, benchmarks | High |
| R3 | Member 3: Frontend Engineer | Functional voice website, audio and API integration | High |
| R4 | Member 4: UI/UX / Mascot Developer | Mascot, animation, visual system and accessibility | Medium–high |
| R5 | Member 5: Medical / Data Engineer | Questionnaire content, database and dashboard | High |

Roles are ownership areas, **not exclusive assignments**. Members can complete checkpoints from any role when free. The default owner reviews work for consistency and is accountable for the overall module, not required to implement every task personally.

### How to claim a checkpoint

1. Select a ready checkpoint below whose dependencies are satisfied. A dependency can be satisfied with an agreed contract/mock when the checkpoint explicitly allows it.
2. Write your name next to `Assignee: —` (or claim the matching GitHub issue) and mark it in progress. One active assignee per checkpoint. Coordinate before modifying overlapping files.
3. Create a branch such as `feat/R3-03-audio-recorder`. Keep PRs scoped to one checkpoint where practical.
4. Verify its acceptance criteria, attach evidence (test output, screenshot, sample payload, benchmark or PR link), and request review from the default role owner or a nominated teammate.
5. Tick the checkbox only after review/merge and successful acceptance checks. A mock is sufficient only where explicitly allowed; do not mark a real integration complete based on mocks.

**Priorities:** P0 = mandatory demo; P1 = polish/extension only after P0 is stable. Dependencies reference checkpoint IDs. `G0`–`G5` are shared integration gates, not extra features. Do not let a blocked task prevent progress on other ready tasks.

## 3. Shared foundation (all members)

- [ ] **G0 — Project initialisation and contracts (P0, Day 1).** Assignee: —  
  **Owner:** R1; all review. Use official Next.js starter and minimal FastAPI setup, GitHub repository, env templates and README. Confirm questionnaire IDs, language codes, UI state names, API response shapes, model adapter boundaries and file ownership.  
  **Done when:** both apps boot locally; `/health` responds; example requests/responses and fixture data are committed; all five teammates can run the starter; no credentials committed. No model inference required for G0.

### Shared contracts agreed at G0

- Language codes: `en`, `zh`, `ms`, `ta`, `bn`, `tl`, `id`. R2-04 detection always requires patient confirmation; manual selection bypasses inference.
- UI states: `idle`, `detecting`, `confirming`, `speaking`, `listening`, `processing`, `clarifying`, `retry`, `complete`, `error` (optional `warming` as a visible substate of processing); add `awaiting_answer_confirmation`, `correcting`, `manual_input`, retaining `confirming` for language confirmation.
- Mascot receives UI state and optional playback amplitude; it never owns recording, API calls, questionnaire state or medical decisions.
- Backend owns current question, clarification count, validation and persistence; frontend renders returned `reply` and `progress`.
- R2's AI adapter returns provisional interpretation/status; Python selects clarification. It cannot confirm an answer, write final answers or advance the questionnaire.
- R5 defines reviewed question wording, completeness rules, canonical question IDs and structured field meanings; R1 implements those rules in the engine.

Example internal AI result (illustrative, not a replacement for `BUILD.md`):

```json
{
  "question_id": "chief_complaint",
  "answer_en": "My stomach hurts.",
  "status": "ok",
  "follow_up_text": null
}
```

An answer can be sufficient for the chief complaint but insufficient for a later location question. Completeness is question-specific; do not mark a response vague just because it is short.

Example public answer response follows `BUILD.md` (`reply` is the actual next spoken prompt):

```json
{
  "status": "clarify",
  "answer_en": "My abdomen hurts.",
  "next_question": null,
  "reply": {
    "text": "您肚子的哪个部位痛？",
    "language": "zh",
    "prompt_id": "example-prompt-id",
    "audio_url": "/api/voice/sessions/example/prompts/example-prompt-id/audio",
    "fallback_audio_url": "/audio/zh/location_clarify.mp3"
  },
  "progress": {"answered": 2, "total": 12}
}
```

The progress object and example IDs above are illustrative; freeze exact types at G0. For `clarify`, the active question ID remains unchanged. No progress advance until the answer is persisted. API credentials remain server-side.

## 4. R1 — Technical Lead & Backend Engineer

**Objective:** deterministic medical questionnaire progression, bounded clarification, integration and security.  
**Primary files:** `backend/app/main.py`, API routes/schemas, `survey.py`, session/security logic, backend tests; `BUILD.md` contract updates. R2 owns model adapters; R5 owns database adapter/migrations and questionnaire data.

- [ ] **R1-01 — API and integration contracts (P0, Day 1).** Assignee: — | Depends: G0  
  Keep existing endpoints/keys; agree additive language revision, pending answer, exact-revision confirm/correct endpoints and states with R2/R3/R5. Define session port for R2-04 and mock contracts.  
  **Done:** Contract tests cover pending/confirm/reject/correct/unsure/skip/decline/unresolved, stale revisions and saved/retry/clarify. No draft is mistaken for saved.

- [ ] **R1-02 — Session and questionnaire state machine (P0, Day 1–2).** Assignee: — | Depends: R1-01; draft R5-01  
  Implement language confirmation, current question, pending interpretation revision and explicit patient decision states using injectable AI/repository mocks.  
  **Done:** Only confirmed eligible facts/states can advance under policy; reject/correct retains question; unknown/declined/skip stay distinct; partial and reconnect flows documented.

- [ ] **R1-03 — Answer validation and bounded follow-up (P0, Day 2).** Assignee: — | Depends: R1-02, R5-02 (draft)  
  Python validates typed fields and question-specific completeness, selects reviewed follow-up at most once and merges supported facts. Never repeatedly ask explicitly unknown/declined details; require confirmation of assembled interpretation.  
  **Done:** Tests cover vague/still-vague/negative/unknown/declined/contradictory/off-topic, no fabricated merges, no silent medication correction and no advance while awaiting confirmation.

- [ ] **R1-04 — API orchestration and error handling (P0, Day 2–3).** Assignee: — | Depends: R1-01, R1-02; R2/R5 interfaces (mocks allowed initially)  
  Wire language, answer, prompt and summary routes to services. Enforce upload limits, timeouts, stale-question errors and busy/retry behavior.  
  **Done:** contract integration tests pass with mocks; actual integration is verified in G2/G3.
- [ ] **R1-05 — Session authorization and secure proxy contract (P0, Day 2–3).** Assignee: — | Depends: R1-01  
  Implement opaque session-token validation, ownership checks, backend shared authentication and request limits; coordinate Modal proxy auth with R2 and Vercel proxy with R3.  
  **Done:** unauthorized requests, cross-session reads and arbitrary TTS requests fail; no secret values in responses or logs.
- [ ] **R1-06 — Persistence, reconnect and idempotency integration (P0, Day 3).** Assignee: — | Depends: R1-03, R5-04  
  Persist exact pending draft/revision and atomically save patient-confirmed answer/state plus progress; bind request IDs and confirmation decisions to revision; restore replies after reconnect.  
  **Done:** Stale confirmation/correction fails; duplicates never advance twice; failed writes show no success; patient confirmation and paramedic verification remain separate.

- [ ] **R1-07 — Stop/handoff and medical safety behavior (P0, Day 2–3).** Assignee: — | Depends: R1-02, R5-02  
  Implement immediate stop action, partial-session persistence, and handoff to a paramedic if patient cannot participate. Coordinate approved warnings with R5/R3/R4.  
  **Done:** patient can stop at any point without waiting for an answer; no forced disclosure, diagnosis or treatment advice; dashboard marks partial interview clearly. Do not rely on AI to decide whether a patient needs urgent care.
- [ ] **R1-08 — End-to-end integration and release coordination (P0, Day 3–5).** Assignee: — | Depends: R1-04–07, G2  
  Resolve contract mismatches, run end-to-end tests, manage merge/release and report blockers.  
  **Done:** G3 and G4 pass or failures are explicitly recorded; feature freeze enforced before judging.

## 5. R2 — AI & Cloud Infrastructure Engineer

**Objective:** real speech pipeline that works within latency and cloud budget. This is the highest technical uncertainty; begin immediately.  
**Primary files:** `backend/app/language_id.py`, `audio.py`, future Whisper/Translator/Qwen adapters, `tts.py`, `backend/modal_app.py`, `scripts/benchmark.py`, AI tests.

- [ ] **R2-01 — Cloud access and cost safeguards (P0, Day 1).** Assignee: — | Depends: none  
  Confirm Modal credits, Azure Speech F0 availability, credentials and account permissions with project owner. Configure one L4 GPU container, scale-to-zero, spend limits if available, no paid upgrades without approval.  
  **Done:** authenticated access works; remaining credits and configured caps documented; secrets stored securely, not in Git or chat. No persistent paid GPU left running.
- [ ] **R2-02 — Model/runtime setup and initial smoke test (P0, Day 1).** Assignee: — | Depends: R2-01  
  Historical R2-02 preparation and actual inference are complete; preserve cached MERaLiON decoder/projector and VoxLingua107 plus compiled CUDA runtime. Reuse the cached Whisper/Qwen4B assets from B. Do not rerun downloads or setup.  
  **Done:** real short audio can reach each model on target infrastructure; memory use and startup results recorded; model license and revision documented. Failures are blockers, not assumed successes.
- [x] **R2-03 — Capability experiments closed — autonomous gate failed (P0, Day 1–2).** Assignee: — | Depends: R2-02; R5-03 fixtures  
  Completed R2-03/B/C; preserve all reports, cached weights and experiments. Owner selected patient-confirmed final architecture; stop model-selection experiments.  
  **Done:** Experiment complete, autonomous quality gate FAIL; no medical-validity claim. See R2_03C_BENCHMARK.md. This closure does not grant a model-quality pass.

- [ ] **R2-04 — Audio preprocessing and language ID adapter (P0, Day 2).** Assignee: — | Depends: R2-02; R1-01 session port (mock allowed)  
  Bound browser audio, normalize via FFmpeg to 16 kHz mono PCM WAV, reuse cached CPU VoxLingua107, return language/score, require patient confirmation or manual selection and persist through compare-and-set session port.  
  **Done:** Standalone tests cover empty/corrupt/silent/oversized/short/long/codec/MIME failures, cleanup, all seven label mappings, low/unsupported confidence, explicit/manual confirmation and stale revisions. CPU real codec/model smoke evidence is distinct from uncompleted real-device/speaker QA. No public routes or R2-05+ features.

- [ ] **R2-05 — Chosen provisional speech interpretation adapter (P0, Day 2).** Assignee: — | Depends: R1-01, R2-04; R5-01 separated field schema (draft)  
  **Status: implementation complete, ready for review; no R2-06–09 started.** Reusable cached Whisper FP16, tested Azure forward plus reverse translation, Qwen4B Q8 constrained provisional extraction and combined service implemented in `backend/app/inference/`. Source/evidence and medicine class/name/dose/frequency/uncertainty remain separate; no save or questionnaire advancement.  
  **Evidence:** 75 local tests pass (25 new); existing regressions and Ruff pass. One two-clip L4 smoke returned matching fictional medication/allergy facts, English bypass and HTTP 200 Mandarin forward/reverse translation; both models resident and then closed; app stopped. No model downloads or new accuracy benchmark. `backend/deploy/modal/R2_05_SETUP.md` and `R2_05_EVIDENCE.json`.  
  **Remaining integration/review:** R1 authorized session/question binding, pending revision/confirmation/persistence orchestration; R5 reviewed field semantics and real conversational QA. These adapters remain provisional, not medically validated. Keep checkbox open until role-owner review/merge under section 2 rules.

- [ ] **R2-06 — Azure TTS and reviewed audio fallback (P0, Day 2).** Assignee: — | Depends: R2-01, R1-01; R5-02 for final reviewed wording  
  **Status: adapter implementation complete, ready for review; no R2-07–09 started.** Reusable `app/inference/tts.py` maps the confirmed language to a tested Azure neural voice (explicit `VOICES` map), synthesizes server-approved native text via the existing `azure-speech` secret and returns browser-playable MP3 (`audio/mpeg`). Bounded text, 12 s timeout, safe error codes, lazy server-only credentials and a bounded cache for static questionnaire prompts only (patient-specific confirmation/clarification never cached). Translation and synthesis stay separate; never confirms, saves or advances.  
  **Evidence:** 95 local tests pass (20 new); existing regressions and Ruff pass. One CPU-only (no GPU) Modal smoke synthesized valid MP3 for all seven languages (en/zh/ms/ta/bn/tl/id), confirmed questionnaire cache hits and un-cached confirmation; app `ap-SPMzgSS1VeIEk1K6Jgs0lI` stopped, 0 tasks. Synthesis latencies 0.67–1.47 s are single observations, not a benchmark; pronunciation/clinical-language quality not established (manual listening pending). `backend/deploy/modal/R2_06_SETUP.md` and `R2_06_EVIDENCE.json`.  
  **Remaining integration/review:** On TTS failure the adapter guarantees the displayed-text fallback by raising; selection of final reviewed **pre-recorded** fallback clips remains an R5/R3 dependency. R1 owns delivery route, off-event-loop serialization and error mapping; R5 owns reviewed wording and stable `prompt_id` cache keys. Keep checkbox open until role-owner review/merge under section 2 rules.
- [ ] **R2-07 — Independent internal AI service deployment and cross-role integration readiness (P0, Day 2–3).** Assignee: — | Depends: R2-02, R2-04, R2-05, R2-06 (R1-01/R1-04 no longer blocking; mocks used)  
  **Status: deployed standalone and ready for review; R2-08/R2-09 not started.** Authenticated internal Modal service `voice-ai-service` (kang889/main): CPU gateway (preprocess, SpeechBrain LID, Azure translation, Azure TTS, health/readiness) and one L4 GPU worker (Whisper Large V3 FP16 + Qwen3-4B Q8 resident, loaded once per container, self-restarting after model timeouts). Bearer auth checked before body read, bounded bodies, 429 on GPU busy, deadlines, no persistence/confirmation/progression. Questionnaire definitions, confirmed language and revisions are request inputs and are echoed back.  
  **Evidence:** full local suite passes, including new service contract/auth and client tests; Ruff passes. Deployed verification with two existing fictional clips: all unauthorized requests 401; cold and warm inference latencies recorded for R2-08; idle scale-to-zero checked. See `backend/deploy/modal/R2_07_SETUP.md` and `R2_07_EVIDENCE.json`.  
  **Integration package:** `R2_INTEGRATION.md` (single reference for all roles), `backend/integration/r2/openapi.json`, `backend/app/service/client.py`, fictional fixtures under `backend/integration/r2/fixtures/`.  
  **Remaining integration:** R1 public routes, session authorization, pending revisions, confirmation transactions and persistence; R3 recording/playback through R1's proxy; R4 state-to-animation implementation; R5 reviewed questionnaire definitions, prompt IDs and wording. Keep checkbox open until role-owner review/merge under section 2 rules.

- [ ] **R2-08 — Performance, budget and demo runbook (P0, Day 3–5).** Assignee: — | Depends: R2-03, R2-06, R2-07  
  Profile end-to-end response time; monitor billable container time and credits; rehearse cold start and warmup. Baseline: R2-07's recorded cold/warm latencies.  
  **Contract rule:** optimisation must preserve the existing internal service contracts (paths, schemas, status values, error codes, HTTP mapping, authentication) so teammates do not rewrite integrations. Additive, backward-compatible changes only; an unavoidable break needs a new `/v2` path alongside `/v1` and teammate agreement. Update `R2_INTEGRATION.md`, OpenAPI and fixtures; keep contract tests passing.  
  **Done:** warm/cold timings, observed usage and troubleshooting steps documented; demo warmup plan and shutdown checklist tested; contract tests unchanged and passing. No cost or latency guarantee without measurements.
- [ ] **R2-09 — Reviewed clarification/confirmation template refinement (P1, Day 4 if P0 stable).** Assignee: — | Depends: R1-03, R5-02, G3  
  Refine deterministic multilingual field-specific clarification and confirmation templates using reviewed wording; no unrestricted LLM question generation.  
  **Architecture rule:** validation and clarification logic must be reusable and independently testable using injected questionnaire definitions and mocked session context; no hardcoded questionnaire wording or session state. R2 may return validation results and reviewed clarification selections; **R1 retains ownership of session progression, confirmation transactions and persistence**; R5 owns reviewed wording. Update `R2_INTEGRATION.md`, OpenAPI and fixtures for any interface change.  
  **Done:** Neutral relevant wording, bounded clarification, no repeated unknown/declined questions and explicit patient decisions pass review; standalone tests with injected definitions and mocked sessions. P1 only after P0; not implemented now.

**All remaining R2 checkpoints:** update `R2_INTEGRATION.md` (and its OpenAPI spec, client and fixtures) whenever internal interfaces or behaviour change.

## 6. R3 — Frontend Application Engineer

**Objective:** functional mobile-first voice interface, including microphone, playback, question text and backend interaction.  
**Primary files:** `frontend/src/app` (or `frontend/app` per G0), patient routes, API proxy, audio hooks, API client and frontend tests. R4 owns mascot component and visual tokens; R5 owns admin pages.

- [ ] **R3-01 — Patient flow and typed state (P0, Day 1).** Assignee: — | Depends: G0, R1-01 (draft)  
  Implement welcome/consent, language confirmation, interview, completion, stopped/error states with mock fixtures.  
  **Done:** mock flow traversable on mobile and desktop; question text always visible in selected language; no real AI dependency.
- [ ] **R3-02 — Microphone recording (P0, Day 1–2).** Assignee: — | Depends: G0  
  Implement MediaRecorder, permission handling, supported MIME negotiation, explicit start/stop, size/duration limits and recording cleanup.  
  **Done:** real short recording captured on tested browsers; denial/no mic/empty recording handled without freezing; upload format accepted by R2-04.
- [ ] **R3-03 — Audio playback and turn-taking (P0, Day 2).** Assignee: — | Depends: R3-01  
  Play authenticated MP3 as Blob URL, fallback clips, replay control and lifecycle cleanup. Disable recording during bot playback.  
  **Done:** sample audio plays; speaking/listening states accurate; failed playback has replay/fallback; microphone never records the bot's own audio; user gesture handles mobile autoplay restrictions.
- [ ] **R3-04 — Typed API client and Vercel proxy (P0, Day 2).** Assignee: — | Depends: R1-01, R1-05 contract  
  Implement allowlisted same-origin proxy, session authorization, request IDs, multipart upload, prompt audio fetch, timeouts and safe retries. Use mock endpoint before Modal deployment.  
  **Done:** mock contract tests pass; server secrets not in browser bundle; oversized/stale/busy requests get usable error states.
- [ ] **R3-05 — Interview, confirmation and correction UX (P0, Day 2–3).** Assignee: — | Depends: R3-01–04, R1-01/04; R5-02 draft (mocks allowed until G2)  
  Show native transcript and interpreted answer; display/speak confirmation and labelled Confirm/Reject/Correct/Unsure/Skip/Decline/Unresolved controls. Voice retry/manual correction creates new pending revision; preserve exact IDs and reconnect state.  
  **Done:** Mock and integration tests reject wrong draft, correct and reconfirm, refuse stale confirmation and preserve progress until atomic confirmed save; no ambiguous spoken auto-confirm.

- [ ] **R3-06 — Mascot integration (P0, Day 2–3).** Assignee: — | Depends: R3-01, R4-03  
  Connect mascot state to actual microphone/playback/network events, not arbitrary timers; apply R4 design system.  
  **Done:** all agreed states trigger correct animation; reduced-motion fallback works; mascot failure does not block questionnaire.
- [ ] **R3-07 — Patient stop/handoff and accessibility (P0, Day 3).** Assignee: — | Depends: R1-07, R4-04  
  Implement prominent stop/seek-human-help controls, manual language correction, large buttons, clear focus and readable status; support non-voice fallback controls where specified.  
  **Done:** user can stop from every active screen; permission denial and error flows remain understandable; screen reader and keyboard basic checks pass; no misleading emergency claims.
- [ ] **R3-08 — Vercel deployment and mobile testing (P0, Day 3–4).** Assignee: — | Depends: R3-04–07, R2-07  
  Deploy frontend, configure server-only variables, test Android Chrome/iPhone Safari if devices available and check mobile data/Wi-Fi.  
  **Done:** public demo URL works from a second device with laptop off; microphone/playback/clarification/recovery tested; no secrets leaked; note any browser not tested.
- [ ] **R3-09 — Optional interaction polish (P1, Day 4).** Assignee: — | Depends: G3  
  Consider silence detection or live waveform; preserve push-to-talk fallback.  
  **Done:** feature measurably improves usability and does not compromise turn-taking or introduce regressions.

## 7. R4 — UI/UX Designer & Mascot Developer

**Objective:** design and implement the friendly, reassuring mascot and visual experience. The mascot is not another AI model; it is an animation component driven by app states.  
**Primary files:** `frontend/components/mascot/` (under chosen source root), `public/mascot/`, design tokens/styles, design source and pitch assets. Coordinate shared CSS/layout with R3; do not independently rebuild the voice logic.

- [ ] **R4-01 — Product identity and visual direction (P0, Day 1).** Assignee: — | Depends: none  
  Develop product name, palette, typography and mascot concept. Aim for warm and professional rather than childish; account for anxious, elderly or injured users. Avoid implying mascot is a clinician or an official ambulance service.  
  **Done:** team approves one visual direction; accessible color contrast and simple controls selected; no unauthorized copyrighted mascot or protected emblems.
- [ ] **R4-02 — Patient interface design (P0, Day 1–2).** Assignee: — | Depends: R4-01, G0 state contract; R1-01 decision states  
  Design mobile layouts for language confirmation, provisional answer review, touch decisions, manual correction, unsure/skip/decline/unresolved, clarification, stop and completion. Include seven-language overflow.  
  **Done:** R3 handoff includes honest provisional/confirmed/review labels, accessible large controls, replay, reduced-motion and screen-reader status. Do not imply the mascot medically verified an answer.

- [ ] **R4-03 — Mascot artwork and React component (P0, Day 1–2).** Assignee: — | Depends: R4-01, G0 state contract  
  Create lightweight 2D mascot using SVG/CSS or Rive; implement component accepting state props. Maintain editable design source and documented assets/licenses.  
  **Done:** standalone preview demonstrates idle, listening, speaking, thinking, clarifying, retry/error and complete states without backend; animation bundle is lightweight and has static fallback.
- [ ] **R4-04 — Animation states and accessible design tokens (P0, Day 2–3).** Assignee: — | Depends: R4-02, R4-03  
  Refine subtle animations and status text including awaiting_answer_confirmation, correcting and manual_input; distinguish provisional from saved and clinically verified. Provide reduced-motion support and status text, not color alone.  
  **Done:** R3 can integrate using agreed props; no rapid flashes or distracting movement; readable typography, contrast and large touch targets verified.
- [ ] **R4-05 — Integrated UI polish (P0, Day 3–4).** Assignee: — | Depends: R3-06, R4-04  
  Review real screens, mobile layouts, long multilingual text, loading/error states and consistency; coordinate fixes with R3.  
  **Done:** mascot reliably reflects actual app state; patient can read questions and reach stop/replay controls; no overflow or overlapping controls on tested screen sizes.
- [ ] **R4-06 — Demo and presentation assets (P1, Day 4–5).** Assignee: — | Depends: R4-01, G3  
  Produce screenshots, short demo storyboard, logo and pitch graphics; use synthetic patient data only.  
  **Done:** assets ready for team pitch, depict actual implemented product rather than unsupported features.
- [ ] **R4-07 — Optional animation refinement (P1, Day 4).** Assignee: — | Depends: G3  
  Add subtle audio-amplitude-driven mouth animation or extra expressions if time allows.  
  **Done:** measured playback sync is acceptable; static/reduced-motion fallback retained. No need for 3D or phoneme-level lip sync.

## 8. R5 — Medical Questionnaire & Dashboard Engineer

**Objective:** transform the supplied patient-history reference into usable questions, data contracts and a protected paramedic summary dashboard. Medical content requires qualified review; this role coordinates review rather than acting as a clinician.  
**Primary files:** `backend/config/survey.json`, `backend/app/repository.py`, `backend/app/summary.py`, `supabase/migrations/`, `frontend/.../admin/`, medical test fixtures and fallback prompt assets.

### Reference questionnaire coverage

The supplied image contains Chief Complaint, LOTAARRRP history, SAMPLE, Medical History, Medications and Allergies. Consolidate overlapping items. Do not infer a diagnosis from medications or patient symptoms. Do not require an unresponsive patient to use the bot.

| Section | Suggested fields | Example prompt (draft, not clinically approved) |
|---|---|---|
| Chief complaint | Main concern; what happened | What is bothering you the most? |
| Location | Where symptoms occur | Where do you feel it? |
| Onset | When symptoms started | When did this start? |
| Type/severity | Description; severity when appropriate | How would you describe it? |
| Associated symptoms | Other symptoms | Have you noticed any other symptoms? |
| Aggravating factors | What makes it worse | What makes it worse? |
| Relieving factors | What makes it better | Does anything make it better? |
| Radiating | Whether/where symptom spreads | Does it spread anywhere else? |
| Reoccurrence | Previous similar episodes | Has this happened before? |
| Precipitating factor/events | Trigger, events or mechanism | What were you doing when it started? |
| Past medical history | Known conditions, recent doctor visits, hospital admissions in past 5 years, surgery, reported diagnoses/reasons where known | Do you have any existing medical conditions? |
| Medications | Regular medications, medication taken before encounter, name/dose/last taken/adherence as known | Are you taking any medication? |
| Allergies | Food/drug/environmental allergies and reactions | Are you aware of any allergies? |

SAMPLE in the supplied reference: Symptoms, Allergies, Medication administered prior to encounter, Past medical history, List of medications, Events. Include all relevant categories in the schema. Keep the live demo short via a clinically reviewed subset; label any unasked fields `not_asked`, never `no`. Medication package inspection, expiry verification and other physical checks belong to the paramedic, not the bot.

- [ ] **R5-01 — Questionnaire inventory and versioned schema (P0, Day 1).** Assignee: — | Depends: none  
  Map reference items to canonical question IDs, field types, applicability and short demo sequence. Separate medication class/form, specific name, dose/unit, frequency and uncertainty; define source/draft/patient-confirmed/paramedic-verified representations and unknown/declined/not-asked/insufficient-detail states.  
  **Done:** mapping table and versioned `survey.json` draft committed; R1 can implement against it; no duplicated questions or inferred medical facts. Clinical review tracked separately in R5-02.
- [ ] **R5-02 — Clinical and multilingual wording review (P0, Day 1–2).** Assignee: — | Depends: R5-01  
  Prepare concise questions, structured confirmation labels/templates, correction/manual-input labels, completeness rules, non-leading follow-ups and stop/handoff messages for all seven target languages. Seek qualified paramedic review and fluent-speaker checks. Record reviewer and version; coordinate reviewed fallback clips with R2.  
  **Done:** coverage and wording reviewed, including conditional pain/severity/medication/allergy items; all seven target language versions and fallback prompts match intended meaning. If review unavailable, label prototype unvalidated and restrict demo to fictional cases; do not claim clinical readiness.
- [ ] **R5-03 — Synthetic patient scenarios and expected outputs (P0, Day 1–2).** Assignee: — | Depends: R5-01 (draft)  
  Prepare fictional cases and recordings across seven target languages with clear, vague, negated, contradictory, unknown, declined and off-topic answers. Include medication and allergy examples where mistranslation matters.  
  **Done:** expected field values and acceptable English meaning documented for each sample; R2 can benchmark and R1/R3 can test without actual patient data.
- [ ] **R5-04 — Supabase schema, repository and access controls (P0, Day 2).** Assignee: — | Depends: R1-01 confirmation contracts, R5-01  
  **Implementation evidence:** The [PostgreSQL migration and setup](supabase/README.md) and [database integration tests](backend/tests/test_r5_postgres.py) cover reconnects, atomic decisions, contributor attribution, independent verification and access controls. Tested on local PostgreSQL 17 with fictional data. Hosted Supabase configuration and role-owner review are pending.
  Add pending-revision/confirmation provenance and language CAS metadata to existing tables/contracts; separate transcript/translation/draft/confirmed answer and paramedic verification; idempotent transactional confirmed save/progress and RLS.  
  **Done:** Real tests cover stale/double confirmation, correction invalidation, failed saves and reconnect; drafts never appear as patient-confirmed; critical facts flagged for paramedic verification. Additive migrations only.

- [ ] **R5-05 — Deterministic English history summary (P0, Day 2–3).** Assignee: — | Depends: R5-01, R5-04; R1-01 confirmation provenance (mock allowed)  
  **Implementation evidence:** The English summary in the session review shows answer revisions, contributor attribution, outstanding questions and disputed helper accounts. SQLite tests cover the Indonesian medication disagreement, translation failure and partial handover after restart. New helper entries can carry an AI translation. Earlier entries retain their original wording. See [review tests](backend/tests/test_review.py).
  Use Python templates only, no LLM. Render confirmed answers, explicit negatives, uncertainty and unresolved fields, with separate labelled draft material and paramedic verification.  
  **Done:** Summary traceable to confirmed revisions; unconfirmed drafts not established facts; missing/unknown/declined/not-asked distinct; partial history reviewable; no inferred diagnosis.

- [ ] **R5-06 — Protected paramedic dashboard (P0, Day 2–3).** Assignee: — | Depends: R1-01, R5-05 (mock output allowed)  
  **Implementation evidence:** The [staff dashboard](frontend/app/paramedic/page.tsx) provides interview history, a follow-up queue, source evidence and attributed review decisions. [Access and concurrency tests](backend/tests/test_staff.py) cover patient isolation and changed evidence. The local browser check exercised a fictional case at desktop and mobile widths.
  Show history and source transcript/translation with distinct draft/patient-confirmed/paramedic-verified status, corrections, uncertainty, critical medicine/allergy verification and unresolved queue.
  **Done:** Fictional cases readable on mobile/desktop; authorized access only; patient confirmation never presented as clinical verification; rejected/superseded drafts cannot masquerade as current confirmed facts.

- [ ] **R5-07 — Real persistence/dashboard integration and clinical fidelity QA (P0, Day 3–4).** Assignee: — | Depends: R5-04–06, R1-06, R2-05  
  Run real interview records through storage and dashboard. Compare original intended meaning against translations and summary, with fluent/qualified reviewers as available.  
  **Done:** every tested field traceable to saved answer; no invented data; errors explicitly logged and reviewed. Unvalidated clinical use remains out of scope.
- [ ] **R5-08 — Demo cases, data handling and handoff checklist (P0, Day 4–5).** Assignee: — | Depends: R5-03, R5-07, R1-07  
  Select fictional demo cases; prepare consent notice, retention/deletion procedure and paramedic review checklist.  
  **Done:** repeatable demo data can be reset; all test records synthetic or appropriately consented non-patient speech; no real patient data sent to cloud providers during hackathon.
- [ ] **R5-09 — Optional dashboard refinement (P1, Day 4).** Assignee: — | Depends: G3  
  Add filters or printable handoff summary if core workflow is stable.  
  **Done:** only authorized access, no information loss or diagnosis claims; core dashboard remains usable without optional feature.

## 9. Integration gates and five-day schedule

These gates are shared team deliverables. A role can finish its mock implementation early, but the product is not complete until the relevant real integration passes.

| Day | R1 Backend | R2 AI/cloud | R3 Frontend | R4 Design | R5 Medical/data | Team milestone |
|---|---|---|---|---|---|---|
| 1 | G0, contracts, engine start | Access, model smoke, benchmark | Mock screens, recorder | Identity, layout, mascot start | Schema, reviews, fixtures | G0; initial model smoke |
| 2 | Validation, routes, auth | Real adapters, TTS, deployment | Playback, proxy, mock interview | Component, animations | DB, summary, dashboard start | G1 and G2 |
| 3 | Real DB integration, handoff | Modal service, integration | Real voice flow, mascot, deployment | Integrated UI | Real dashboard and QA | G3 end-to-end |
| 4 | Fixes, acceptance tests | Latency/cost, seven-language conversational QA | Mobile/error tests | Accessibility/polish | Clinical fidelity and demo cases | G4 release gate |
| 5 | Feature freeze, release | Warmup, monitor | Demo URL/recovery | Pitch visuals | Demo data/handoff | G5 rehearsal and shutdown |

- [ ] **G1 — AI viability (Day 1–2).** Assignee: — | Lead R2; depends R2-02/03/06. Historical autonomous G1 quality failed and remains disclosed; final workflow integration requires real language ID, provisional extraction, correction/confirmation and TTS tested in the seven target languages. Record accuracy, latency, failures and costs. Frontend mock work may proceed in parallel; do not promise support for failed languages.
- [ ] **G2 — Component integration (Day 2–3).** Assignee: — | Lead R1; depends R1-04, R2-04–07, R3-02–05. Browser recording reaches actual deployed AI service; interpreted answer returned and spoken interpretation/confirmation plays without saving the draft. Include exact-revision rejection/correction and stale confirmation checks. Use a test session and reviewed sample text. No fake success.
- [ ] **G3 — Full product (Day 3).** Assignee: — | All; depends R1-03/05–07, R2-06/07, R3-05–08 (deployment may be finalised in G4), R4-03/04, R5-04–07. Complete one real fictional patient interview with detection, confirmation, speech + text, vague-answer clarification, patient rejection/correction and explicit confirmed persistence, deterministic English summary and protected dashboard. Verify reviewed clarification and TTS fallback.
- [ ] **G4 — Release acceptance (Day 4).** Assignee: — | All; depends G3. Evaluate all seven target languages, mobile devices, failure/recovery, security, meaning preservation and latency; record failures honestly. No new P1 work until P0 blockers resolved. Use scope reduction only with team approval and explicit disclosure.
- [ ] **G5 — Demo rehearsal (Day 5).** Assignee: — | All; depends G4. Rehearse QR/link on another phone, warm Modal for demo, confirm remaining credits and Azure quota, reset fictional records, prepare offline video/screenshots as backup (label them), freeze features, restore scale-to-zero and stop compute after judging.

## 10. Work-stealing queue — what to pick up when free

| If you finish early… | Ready work to take, subject to dependencies | Coordinate with |
|---|---|---|
| R1 Backend | R5-04 DB migration tests; R2-05 response validation tests; R3-04 API contract tests; G4 security and retry QA | R5/R2/R3 |
| R2 AI/cloud | R5-03 multilingual recordings/benchmark fixtures; R3-03 playback debugging; R1-03 malformed-output tests | R5/R3/R1 |
| R3 Frontend | R5-06 dashboard components; R4-05 layout fixes; R1-01 frontend fixture/type validation | R5/R4/R1 |
| R4 Design | R5-06 dashboard usability/layout; R5-02 fallback asset organization (reviewed text only); R3-07 accessibility QA; G5 storyboard | R5/R3 |
| R5 Medical/data | R1-03 completeness test cases; R2-03 translation evaluation; R3-05 interview scenario QA; G5 demo rehearsal | R1/R2/R3 |

**Order of priority:** unblock G1/G2 → finish P0 integration → test clinical fidelity and failure modes → polish. Choose work by current blockers and skills, not by role number. Do not change model/stack or clinical wording independently. Prefer small PRs and avoid simultaneous edits to the same files.

## 11. Shared acceptance checklist

- [ ] Website loads on mobile with a friendly mascot and readable question text.
- [ ] Initial 3–5 seconds of speech detect the candidate language; patient confirms or corrects it.
- [ ] Bot speaks in the confirmed target language (English/Mandarin/Malay/Tamil/Bengali/Tagalog/Indonesian); all seven tested where reviewed; disclose each untested language and results recorded.
- [ ] Patient can answer using voice without typing in normal flow.
- [ ] Clear interpretations remain pending until exact-revision patient confirmation; reject/correct/unsure/skip/decline/unresolved work. Vague answers get at most one reviewed clarification; no repeated explicit unknown/declined question.
- [ ] Reviewed deterministic clarification and confirmation templates work; TTS audio fallback works if Azure fails.
- [ ] English answer preserves meaning, negation and uncertainty; no invented medical facts.
- [ ] Session progress and pending clarification survive refresh/restart; duplicate submission does not duplicate/advance.
- [ ] Patient can stop immediately; partial data and unasked fields correctly marked; urgent care not delayed.
- [ ] Protected dashboard shows patient-reported chief complaint, history, medication, allergy and unresolved information; final English summary traceable to answers.
- [ ] No real patient data in demo; raw audio not retained by default; secrets not exposed; authorization tested.
- [ ] Real deployment works with development laptop off; Modal scale-to-zero and spend monitoring verified.
- [ ] Benchmark actual results against BUILD.md targets: warm language ID ≤2 s, median answer-to-next-question playback ≤3 s, p95 ≤6 s, summary ≤10 s or template fallback; cold starts separately reported. Target ≥90% correct language IDs and meaning-preserving answers on test set, with sample sizes disclosed; this is not a clinical validation threshold.
- [ ] Final demo uses fictional scenarios and discloses untested languages, fallbacks, limitations and any missed targets.

## 12. Medical safety and data protection (non-negotiable)

- Intended for consenting patients able to communicate when a paramedic determines participation is appropriate. Do not use as a gate before emergency assessment, transport or treatment.
- If unconscious, unable to respond, distressed or unwilling, stop the interview and hand control to a human. The bot is not an emergency monitoring or autonomous triage system; no AI-based assessment determines whether assistance is needed.
- Collect information only. Never diagnose, prescribe, advise treatment, infer conditions from drugs or claim clinical accuracy.
- Explicitly preserve `no`, `unknown`, `not_asked`, `declined` and `insufficient_detail`; never silently substitute one for another. Mark translations/interpretations as provisional until patient confirmation; even confirmed information still requires paramedic verification, especially critical medication/dose/allergy facts.
- Keep individual answers independent of the summary. Use source/turn traceability for corrections, especially allergies, medication and symptom negation.
- Use fictional patient records for hackathon. Obtain consent for volunteer test speech; avoid real clinical data. Delete temporary recordings, limit data collection, protect access and do not log personal health information.
- Before any real clinical pilot, obtain qualified clinical review, privacy/security and institutional approval appropriate to Singapore and the deployment context. These are not completed by this hackathon plan.

## 13. Demo script and ownership

1. R3/R4: show QR code, open mobile site, introduce friendly mascot.
2. R2: speak in a tested non-English language; show detected language confirmation.
3. R1/R3: bot speaks reviewed medical questions and displays text; user responds naturally.
4. R1/R2: provide a vague answer; bot asks one relevant clarification, then presents the assembled interpretation for confirmation. Reject once, correct and confirm before continuing.
5. R5: open protected paramedic dashboard; show structured English history, unknown fields and final summary.
6. All: explain measured performance, model limitations, privacy safeguards and future local dialect fine-tuning. Do not claim clinical deployment or autonomous diagnosis.

## 14. Technical references

Use `BUILD.md` for exact endpoints, configuration, environment variables, model setup and budget policy. These links are implementation references, not proof the system has been tested. MERaLiON is a historical reference only; the final active Qwen4B/Whisper/Translator references are in BUILD:

- [Official Next.js project structure](https://nextjs.org/docs/app/getting-started/project-structure)
- [FastAPI larger applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [FastAPI full-stack template](https://github.com/fastapi/full-stack-fastapi-template)
- [MERaLiON-2-3B-GGUF](https://huggingface.co/MERaLiON/MERaLiON-2-3B-GGUF)
- [VoxLingua107-ECAPA](https://huggingface.co/speechbrain/lang-id-voxlingua107-ecapa)
- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [Modal docs](https://modal.com/docs), [pricing](https://modal.com/pricing)
- [Azure TTS REST API](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/rest-text-to-speech), [language support](https://learn.microsoft.com/en-us/azure/ai-services/speech-service/language-support?tabs=text-to-speech)
- [Browser MediaRecorder](https://developer.mozilla.org/en-US/docs/Web/API/MediaRecorder)
- [Rive React runtime](https://github.com/rive-app/rive-react) (optional; SVG/CSS is simpler)
- [Supabase local development](https://supabase.com/docs/guides/local-development), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)

**Planning assumptions:** five-day duration, five members with mixed engineering/design skills, existing BUILD.md stack. Actual skill distribution, model accuracy, cloud budget, clinical review and device availability are not yet confirmed. Adjust assignments as needed; do not weaken safety or misrepresent testing to meet a deadline.
