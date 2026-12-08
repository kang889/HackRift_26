# Review of patient history prompts

The catalog targets the five-question demo in `../survey.json`. Its keys identify the exact text for display, speech and review. Missing patient questions, clarifications and messages have been copied into the live survey for all seven languages, for **fictional demo testing only**. Existing survey wording is preserved. This does not mark any draft as clinically or linguistically reviewed. Extended location, severity, allergy reaction and last-dose prompts remain candidates for conditional use.

| Prompt or decision                          | When to use it                                                                                                                                                                          |
| ------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `patient` / `helper`                        | Ask the patient directly when they supply the answer, even if someone else holds the phone. Use the helper wording when asking for the helper's knowledge.                              |
| `chief_complaint.clarify` / `onset.clarify` | Clarify an unintelligible or incomplete concern or onset once. Approximate timing and short clear answers are sufficient.                                                               |
| History, medicine or allergy clarification  | Ask once about a missing required detail. Accept an explicit unknown, negative or refusal immediately. Ask for a reaction or last dose only when a substance or medicine was reported.  |
| `message.confirm`                           | Insert the current revision's interpretation in the selected language into the single `{answer}` placeholder. Never voice an English rendering as if it were the native interpretation. |
| `decision.*`                                | Confirm the exact revision, reject it, correct it, or record uncertainty, skip, refusal or unresolved meaning independently. A helper's own account retains its source.                 |
| `message.stopped` / `message.complete`      | Use the corresponding session state. The handover can include unanswered questions.                                                                                                     |

## Review and audio handoff

A qualified reviewer checks the English meaning, applicability, completeness and neutral wording. A fluent speaker for each language checks both modes, every choice, confirmation with a fictional inserted answer, and recorded or synthesized playback. Record reviewer, date and version in the catalog after actual review. Reset the affected review when the text changes.

After review, update the corresponding survey maps with the approved wording and coordinate other controls with R3. For a static fallback, hand R2/R3 the wording version, prompt key, language and clip produced from exactly that text. Patient-specific confirmation is generated from the current English interpretation and translated in full into the confirmed language, so English field labels and values cannot be mistaken for a native-language confirmation. Translation failure remains labelled English. There are no approved fallback recordings in this draft.
