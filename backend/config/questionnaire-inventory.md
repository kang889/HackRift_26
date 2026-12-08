# Patient history inventory

Version `0.2-draft` of `survey.json` is an unreviewed questionnaire for fictional cases. The first five rows are the live interview, in order. Each field carries a reported value, an evidence excerpt and an assertion. Times and doses retain the speaker's units and precision.

| Reference item | Question ID | Fields (reported text) | When to use |
|---|---|---|---|
| Chief complaint / symptoms | `chief_complaint` | `main_concern` | Every demo interview |
| Onset | `onset` | `onset_time` | Every demo interview, approximate times accepted |
| Known conditions and reported diagnoses | `past_medical_history` | `conditions` | Every demo interview, allow multiple reported conditions |
| Regular medicines, prescription and nonprescription products, supplements and traditional medicines | `medications` | `medication_class`, `medication_name`, `dosage`, `frequency`, `dose_unit`, `last_taken` | Every demo interview, collect details when a medicine is reported |
| Drug, food and environmental allergies | `allergies` | `allergen`, `reaction` | Every demo interview, record reaction when known |
| Symptom location | `location` | `body_location` | Extended only. When the location is relevant to the concern. |
| Symptom description | `character` | `description` | Extended only. When the patient can describe the symptom. |
| Pain or discomfort severity | `severity` | `reported_severity` | Extended only. When the patient reports pain or discomfort. |
| Associated symptoms | `associated_symptoms` | `other_symptoms` | Extended only. When discussing the current episode. |
| Aggravating factors | `aggravating_factors` | `aggravating_factors` | Extended only. When a change in symptoms is reported or relevant. |
| Relieving factors | `relieving_factors` | `relieving_factors` | Extended only. When a change in symptoms is reported or relevant. |
| Spread of symptoms | `radiation` | `spread` | Extended only. When a symptom has a location. |
| Previous similar episodes | `recurrence` | `previous_episodes` | Extended only. When discussing the current episode. |
| Events before onset | `preceding_events` | `event` | Extended only. When discussing the current episode. |
| Recent doctor visits | `recent_care` | `visits` | Extended only. Optional history detail, dates and reasons as known. |
| Hospital admissions | `hospital_admissions` | `admissions` | Extended only. Optional history detail, including admissions in the past five years when known. |
| Surgery | `operations` | `operations` | Extended only. Optional history detail, dates and reasons as known. |
| Medicines taken for this episode | `episode_medicines` | `episode_medicines` | Extended only. Include only medicines actually reported for this episode. |
| Missed doses or changes | `medication_changes` | `reported_changes` | Extended only. When a medicine is reported. |
| Last food or drink | `last_intake` | `intake` | Extended only. Optional additional context if the patient wishes to continue. |

## Reading the record

- `questions[].fields[].required` controls the one clarification opportunity. An explicit negative, unknown or refusal satisfies the corresponding required field. An omitted or vague detail may prompt one clarification. Optional fields never hold up a handover.
- For “a tablet every morning”, preserve the form and frequency. If the speaker explicitly cannot name it, mark the name unknown. An omitted dose remains insufficient detail. Keep separate medicines associated with their own details in the source account. Leave ambiguous associations unresolved.
- Keep the native response and English translation with the provisional fields. Patient confirmation refers to the exact pending revision. Corrections require a new decision. The paramedic's verification is independent.
- A helper operating the phone can enter a patient's own answer. A caregiver's personal knowledge or a bystander's observation is a separate account. The `contributor_contract` describes this proposed data exchange for R1/R5 persistence work. The current patient-only endpoint cannot record independent helper accounts.
- The short demo does not ask the extended questions. The summary labels them as unasked. An explicit “none known”, an unanswered question, a skipped question and a disputed account carry different meanings.
