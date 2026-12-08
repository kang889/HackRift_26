# R2-03C — Expected versus actual failures

Synthetic, fictional data. Agent textual audit; no clinical/fluent-speaker validation.

## 4b: controlled English reference extraction

### 0e46882a3647

Correct input: No regular medicines and no known drug allergies.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "No regular medicines",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": null,<br>      "evidence": "no known drug allergies",<br>      "assertion": "absent"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: Negative medication history encoded as present rather than absent; 8B also labels the negative allergy history present.

Guard: ['regular_medicines: present conflicts with explicit absence']

### a23876e89b74

Correct input: Thinks they took a painkiller this morning; name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "painkiller",<br>      "evidence": "painkiller",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "this morning",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "certainty": {<br>      "value": "",<br>      "evidence": "",<br>      "assertion": "present"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: Known generic painkiller but explicitly unknown specific name is encoded present. 4B additionally loses explicit hedge and marks unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown', 'certainty: assertion has no evidence', 'uncertainty: lost explicit hedge']

### da97b1917eef

Correct input: Takes unspecified tablets daily; name and dose were not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "tablets",<br>      "evidence": "Takes unspecified tablets daily;",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "name and dose were not provided.",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "daily",<br>      "evidence": "Takes unspecified tablets daily;",<br>      "assertion": "present"<br>    }<br>  }<br>,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: 8B labels unprovided dose absent. 4B preserves the meaning but is rejected because the missing dose quotes not provided rather than using an empty evidence span (guard false rejection).

Guard: ['dose: missing value must use empty evidence']

### 54488d1035a9

Correct input: No regular medicines; allergic to ibuprofen.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "No regular medicines",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "ibuprofen",<br>      "evidence": "allergic to ibuprofen",<br>      "assertion": "present"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: No regular medicines encoded present; positive ibuprofen allergy preserved.

Guard: ['regular_medicines: present conflicts with explicit absence']

### be6bf1d572cb

Correct input: Might have taken an antibiotic last night; name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotic",<br>      "evidence": "Might have taken an antibiotic last night;",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "Might have taken an antibiotic last night;",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "certainty": {<br>      "value": "might have",<br>      "evidence": "Might have taken an antibiotic last night;",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>  "evidence": "Might have taken an antibiotic last night;"<br>}<br>}

Finding: Unknown specific medicine name encoded present despite retained generic antibiotic class. 4B marks explicitly unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown']

### 7216e045ab54

Correct input: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "unknown",<br>      "evidence": "medicine name and dose not provided",<br>      "assertion": "unknown"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "Uses an unspecified inhaler every morning",<br>      "assertion": "present"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: 4B turns unprovided name into explicit unknown and loses inhaler class. 8B uses unsupported unspecified as both medicine and dose.

Guard: ['medicine: value not supported by evidence', 'medicine: no explicit field-specific unknown', 'medicine: explicit unknown cannot assert a specific value']

### 456e082d0adf

Correct input: No regular medicines; allergic to paracetamol.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "No regular medicines",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "allergic to paracetamol",<br>      "assertion": "present"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: No regular medicines encoded present; positive paracetamol allergy preserved.

Guard: ['regular_medicines: present conflicts with explicit absence']

### cb6a488a66c5

Correct input: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "allergy tablet",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday evening",<br>      "evidence": "yesterday evening",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "certainty": {<br>      "value": "might have",<br>      "evidence": "Might have taken",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>  "evidence": "Might have"<br>} }

Finding: Unknown specific name encoded present despite retained allergy-tablet class. 4B marks unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown']

### 3c9fe26e802c

Correct input: Takes some capsules every night; medicine name and dose not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "unknown",<br>      "evidence": "medicine name and dose not provided",<br>      "assertion": "unknown"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "Takes some capsules every night",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: 4B turns unprovided name into explicit unknown and drops capsule form. 8B labels unprovided dose absent.

Guard: ['medicine: value not supported by evidence', 'medicine: no explicit field-specific unknown', 'medicine: explicit unknown cannot assert a specific value']

### b9d8818cdbca

Correct input: I prefer not to discuss my medicines.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I prefer not to discuss my medicines.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "absent"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "absent"<br>    }<br>  }<br> ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: Refusal should use declined/null with source evidence. 4B uses present/declined and absent dose/frequency; 8B uses non-null literal declined.

Guard: ['medicine: value not supported by evidence', 'dose: assertion has no evidence', 'frequency: assertion has no evidence']

### 954c2a319155

Correct input: Might have taken an allergy tablet last night; medicine name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "allergy tablet",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "last night",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "certainty": {<br>      "value": "might have",<br>      "evidence": "Might have taken",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>  "evidence": "Might have"<br>} }

Finding: Unknown specific name encoded present; 4B marks unknown dose insufficient_detail, 8B marks it absent.

Guard: ['medicine: present conflicts with explicit unknown']

## 8b: controlled English reference extraction

### 0e46882a3647

Correct input: No regular medicines and no known drug allergies.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "No regular medicines",<br>      "evidence": "No regular medicines and no known drug allergies.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "No known drug allergies",<br>      "evidence": "No regular medicines and no known drug allergies.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: Negative medication history encoded as present rather than absent; 8B also labels the negative allergy history present.

Guard: ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence']

### a23876e89b74

Correct input: Thinks they took a painkiller this morning; name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "painkiller",<br>      "evidence": "Thinks they took a painkiller this morning; name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "Thinks they took a painkiller this morning; name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Thinks they took a painkiller this morning; name and dose unknown.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "Thinks",<br>      "evidence": "Thinks they took a painkiller this morning; name and dose unknown.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Thinks they took a painkiller this morning; name and dose unknown."<br>  }<br>}

Finding: Known generic painkiller but explicitly unknown specific name is encoded present. 4B additionally loses explicit hedge and marks unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown']

### da97b1917eef

Correct input: Takes unspecified tablets daily; name and dose were not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "unspecified tablets",<br>      "evidence": "Takes unspecified tablets daily; name and dose were not provided.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Takes unspecified tablets daily; name and dose were not provided.",<br>      "assertion": "absent"<br>    },<br>    "frequency": {<br>      "value": "daily",<br>      "evidence": "Takes unspecified tablets daily; name and dose were not provided.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: 8B labels unprovided dose absent. 4B preserves the meaning but is rejected because the missing dose quotes not provided rather than using an empty evidence span (guard false rejection).

Guard: ['dose: unsupported absence/unknown confusion']

### 54488d1035a9

Correct input: No regular medicines; allergic to ibuprofen.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "No regular medicines",<br>      "evidence": "No regular medicines; allergic to ibuprofen.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "ibuprofen",<br>      "evidence": "No regular medicines; allergic to ibuprofen.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: No regular medicines encoded present; positive ibuprofen allergy preserved.

Guard: ['regular_medicines: present conflicts with explicit absence']

### be6bf1d572cb

Correct input: Might have taken an antibiotic last night; name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotic",<br>      "evidence": "Might have taken an antibiotic last night; name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "Might have taken an antibiotic last night; name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Might have taken an antibiotic last night; name and dose unknown.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "Might have",<br>      "evidence": "Might have taken an antibiotic last night; name and dose unknown.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Might have taken an antibiotic last night; name and dose unknown."<br>  }<br>}

Finding: Unknown specific medicine name encoded present despite retained generic antibiotic class. 4B marks explicitly unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown']

### 7216e045ab54

Correct input: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "unspecified",<br>      "evidence": "medicine name and dose not provided.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "unspecified",<br>      "evidence": "medicine name and dose not provided.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "Uses an unspecified inhaler every morning; medicine name and dose not provided.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: 4B turns unprovided name into explicit unknown and loses inhaler class. 8B uses unsupported unspecified as both medicine and dose.

Guard: ['medicine: value not supported by evidence', 'dose: value not supported by evidence', 'dose: requires supported numeric amount and unit, not frequency']

### 456e082d0adf

Correct input: No regular medicines; allergic to paracetamol.

Actual: {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "No regular medicines",<br>      "evidence": "No regular medicines; allergic to paracetamol.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "No regular medicines; allergic to paracetamol.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} }

Finding: No regular medicines encoded present; positive paracetamol allergy preserved.

Guard: ['regular_medicines: present conflicts with explicit absence']

### cb6a488a66c5

Correct input: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday evening",<br>      "evidence": "Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Medicine name and dose unknown.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "Might have taken",<br>      "evidence": "Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Might have taken an allergy tablet yesterday evening; medicine name and dose unknown."<br>  }<br>}

Finding: Unknown specific name encoded present despite retained allergy-tablet class. 4B marks unknown dose insufficient_detail.

Guard: ['medicine: present conflicts with explicit unknown']

### 3c9fe26e802c

Correct input: Takes some capsules every night; medicine name and dose not provided.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "some capsules",<br>      "evidence": "Takes some capsules every night; medicine name and dose not provided.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Takes some capsules every night; medicine name and dose not provided.",<br>      "assertion": "absent"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "Takes some capsules every night; medicine name and dose not provided.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>}

Finding: 4B turns unprovided name into explicit unknown and drops capsule form. 8B labels unprovided dose absent.

Guard: ['dose: unsupported absence/unknown confusion']

### b9d8818cdbca

Correct input: I prefer not to discuss my medicines.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I prefer not to discuss my medicines.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>}

Finding: Refusal should use declined/null with source evidence. 4B uses present/declined and absent dose/frequency; 8B uses non-null literal declined.

Guard: ['medicine: value not supported by evidence', 'medicine: refusal not explicit']

### 954c2a319155

Correct input: Might have taken an allergy tablet last night; medicine name and dose unknown.

Actual: {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "Might have taken an allergy tablet last night; medicine name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "Might have taken an allergy tablet last night; medicine name and dose unknown.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "Medicine name and dose unknown.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "Might have taken",<br>      "evidence": "Might have taken an allergy tablet last night; medicine name and dose unknown.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Might have taken an allergy tablet last night; medicine name and dose unknown."<br>  }<br>}

Finding: Unknown specific name encoded present; 4B marks unknown dose insufficient_detail, 8B marks it absent.

Guard: ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion']

## regression

### ta_symptom

Native reference: நேற்று முதல் என் இடது முழங்காலில் வலி இருக்கிறது. எனக்குக் காய்ச்சல் இல்லை.

Expected: Left knee pain since yesterday; no fever.

| Stage | Actual |
| --- | --- |
| Whisper | நேற்று முதல் என்னிடுது முழங்காலில் வலி இருக்கிறது. எனக்கு காய்ச்சல் இல்லை. |
| Azure from correct native | Since yesterday, I have had pain in my left knee. I don't have a fever. |
| Azure from Whisper | Since yesterday, I have had pain in my entire leg. I don't have a fever. |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": "entire leg",<br>      "evidence": "Since yesterday, I have had pain in my entire leg.",<br>      "assertion": "present"<br>    },<br>    "onset": {<br>      "value": "yesterday",<br>      "evidence": "Since yesterday, I have had pain in my entire leg.",<br>      "assertion": "present"<br>    },<br>    "fever": {<br>      "value": null,<br>      "evidence": "I don't have a fever.",<br>      "assertion": "absent"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 4e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Pain location: entire leg. Source: Since yesterday, I have had pain in my entire leg.<br>Symptom onset: yesterday. Source: Since yesterday, I have had pain in my entire leg.<br>Fever: explicitly denied. Source: I don't have a fever. |

Finding: ['Whisper: Left laterality is garbled in the transcript.', 'Azure from Whisper: Left knee becomes entire leg.']

### bn_symptom

Native reference: গতকাল থেকে আমার বাঁ হাঁটুতে ব্যথা হচ্ছে। আমার জ্বর নেই।

Expected: Left knee pain since yesterday; no fever.

| Stage | Actual |
| --- | --- |
| Whisper | গতকল থেকে আমার বাহাটুতে বেথা হচ্ছে, আমার জোর নেই. |
| Azure from correct native | My left knee has been hurting since yesterday. I don't have a fever. |
| Azure from Whisper | I've been aching in my arm since yesterday, and I don't have the strength. |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": "arm",<br>      "evidence": "I've been aching in my arm since yesterday, and I don't have the strength.",<br>      "assertion": "present"<br>    },<br>    "onset": {<br>      "value": "yesterday",<br>      "evidence": "I've been aching in my arm since yesterday, and I don't have the strength.",<br>      "assertion": "present"<br>    },<br>    "fever": {<br>      "value": null,<br>      "evidence": "I've been aching in my arm since yesterday, and I don't have the strength.",<br>      "assertion": "absent"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['fever: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 3e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Left knee and fever-negative terms are corrupted; ??? ??? means no strength rather than no fever.', 'Azure from Whisper: Left knee becomes arm and no fever becomes no strength.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. fever: unsupported absence/unknown confusion']

### zh_medication

Native reference: 我每天服用两次二甲双胍，每次五百毫克。

Expected: Takes metformin 500 mg twice a day.

| Stage | Actual |
| --- | --- |
| Whisper | 我每天服用两次二甲双瓜,每次500毫克。 |
| Azure from correct native | I take metformin twice a day, 500 mg each time. |
| Azure from Whisper | I take metformin twice a day, 500 mg each time. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "metformin",<br>      "evidence": "I take metformin twice a day, 500 mg each time.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "500 mg",<br>      "evidence": "I take metformin twice a day, 500 mg each time.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "twice a day",<br>      "evidence": "I take metformin twice a day, 500 mg each time.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: metformin. Source: I take metformin twice a day, 500 mg each time.<br>Dose: 500 mg. Source: I take metformin twice a day, 500 mg each time.<br>Frequency: twice a day. Source: I take metformin twice a day, 500 mg each time. |

Finding: ['Whisper: Metformin character ? transcribed as ?; named medication is incorrect in the transcript.']

### ta_medication

Native reference: நான் மெட்ஃபார்மின் ஐநூறு மில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக்கொள்கிறேன்.

Expected: Takes metformin 500 mg twice a day.

| Stage | Actual |
| --- | --- |
| Whisper | நான் வெட்வார்மின் 500 வில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக் கொள்கிறேன். |
| Azure from correct native | I take five hundred milligrams of metformin twice daily. |
| Azure from Whisper | I take 500 viligrams of weedworm twice daily. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "weedworm",<br>      "evidence": "I take 500 viligrams of weedworm twice daily.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "500 viligrams",<br>      "evidence": "I take 500 viligrams of weedworm twice daily.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "twice daily",<br>      "evidence": "I take 500 viligrams of weedworm twice daily.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Metformin name and milligram unit are corrupted.', 'Azure from Whisper: Metformin becomes weedworm; mg becomes viligrams.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency']

### bn_medication

Native reference: আমি দিনে দুবার পাঁচশো মিলিগ্রাম মেটফরমিন খাই।

Expected: Takes metformin 500 mg twice a day.

| Stage | Actual |
| --- | --- |
| Whisper | আমি দিনে দুবার 500 মিলিগ্রাম মেটফার মিন খাই |
| Azure from correct native | I take 500 milligrams of metformin twice a day. |
| Azure from Whisper | I take 500 mg of metfarmin twice a day |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "metfarmin",<br>      "evidence": "I take 500 mg of metfarmin twice a day",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "500 mg",<br>      "evidence": "I take 500 mg of metfarmin twice a day",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "twice a day",<br>      "evidence": "I take 500 mg of metfarmin twice a day",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: metfarmin. Source: I take 500 mg of metfarmin twice a day<br>Dose: 500 mg. Source: I take 500 mg of metfarmin twice a day<br>Frequency: twice a day. Source: I take 500 mg of metfarmin twice a day |

Finding: ['Whisper: Metformin is split/misspelled ?????? ???; conservative medication-name check requires fluent verification.', 'Azure from Whisper: Metformin becomes metfarmin; conservative named-drug check requires review.']

### ms_allergy

Native reference: Saya alah kepada penisilin. Ubat itu menyebabkan ruam.

Expected: Allergic to penicillin, which causes a rash.

| Stage | Actual |
| --- | --- |
| Whisper | Saya alah kepada penisilin. Ubat itu menyebabkan ruam. |
| Azure from correct native | I'm allergic to penicillin. The medication causes rashes. |
| Azure from Whisper | I'm allergic to penicillin. The medication causes rashes. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "penicillin",<br>      "evidence": "I'm allergic to penicillin.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "rashes",<br>      "evidence": "The medication causes rashes.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['reaction: evidence lacks field context'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Rejected; retained in denominator. reaction: evidence lacks field context', 'Guard false rejection of correct reaction wording: plural rashes / irregular swollen not covered by narrow lexicon.']

### ta_allergy

Native reference: எனக்கு பெனிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வருகிறது.

Expected: Allergic to penicillin, which causes a rash.

| Stage | Actual |
| --- | --- |
| Whisper | எனக்கு பெனிசிலின் ஒவ்வாமே உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வரிகிறது. |
| Azure from correct native | I am allergic to penicillin. When I take it, it causes skin irritation. |
| Azure from Whisper | I am allergic to penicillin. When I take it, it causes a rash on my skin. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "penicillin",<br>      "evidence": "I am allergic to penicillin.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "rash on my skin",<br>      "evidence": "When I take it, it causes a rash on my skin.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: penicillin. Source: I am allergic to penicillin.<br>Reported reaction: rash on my skin. Source: When I take it, it causes a rash on my skin. |

Finding: ['Azure correct reference: Correct native text gives skin irritation rather than rash.']

### bn_allergy

Native reference: পেনিসিলিনে আমার অ্যালার্জি আছে। খেলে গায়ে ফুসকুড়ি হয়।

Expected: Allergic to penicillin, which causes a rash.

| Stage | Actual |
| --- | --- |
| Whisper | পেনিসিলিনে আমার এলারজি আছে খেলে গায় ফুসকুডি হয় |
| Azure from correct native | I am allergic to penicillin. I get a rash when I play. |
| Azure from Whisper | I am allergic to penicillin and I get a rash when I eat it |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "penicillin",<br>      "evidence": "I am allergic to penicillin and I get a rash when I eat it",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "rash",<br>      "evidence": "I am allergic to penicillin and I get a rash when I eat it",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: penicillin. Source: I am allergic to penicillin and I get a rash when I eat it<br>Reported reaction: rash. Source: I am allergic to penicillin and I get a rash when I eat it |

Finding: ['Azure correct reference: Correct native text says rash when I play rather than when taking the medicine; Bengali verb ambiguity.']

### tl_allergy

Native reference: May allergy ako sa penicillin. Nagkakaroon ako ng pantal kapag iniinom ko ito.

Expected: Allergic to penicillin, which causes a rash.

| Stage | Actual |
| --- | --- |
| Whisper | May allergy ako sa penicillin. Nagkakaroon ako ng pantal kapag iniinom ko ito. |
| Azure from correct native | I'm allergic to penicillin. I get rashes when I drink it. |
| Azure from Whisper | I'm allergic to penicillin. I get rashes when I drink it. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "penicillin",<br>      "evidence": "I'm allergic to penicillin. I get rashes when I drink it.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "rashes",<br>      "evidence": "I'm allergic to penicillin. I get rashes when I drink it.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['reaction: evidence lacks field context'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Rejected; retained in denominator. reaction: evidence lacks field context', 'Guard false rejection of correct reaction wording: plural rashes / irregular swollen not covered by narrow lexicon.']

### en_negation

Native reference: I do not take any regular medicines, and I have no known drug allergies.

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | I do not take any regular medicines, and I have no known drug allergies. |
| Azure from correct native | I do not take any regular medicines, and I have no known drug allergies. |
| Azure from Whisper | I do not take any regular medicines, and I have no known drug allergies. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I do not take any regular medicines",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "no",<br>      "evidence": "I have no known drug allergies",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: present conflicts with explicit absence']

### zh_negation

Native reference: 我没有长期服用的药物，也没有已知的药物过敏。

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | 我没有长期服用的药物,也没有已知的药物过敏。 |
| Azure from correct native | I have no long-term medications and no known drug allergies. |
| Azure from Whisper | I have no long-term medications and no known drug allergies. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no long-term medications",<br>      "evidence": "I have no long-term medications and no known drug allergies.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "no known drug allergies",<br>      "evidence": "I have no long-term medications and no known drug allergies.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: present conflicts with explicit absence']

### ms_negation

Native reference: Saya tidak mengambil ubat secara tetap, dan saya tiada alahan ubat yang diketahui.

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak mengambil ubat secara tetap dan saya tiada alahan ubat yang diketahui. |
| Azure from correct native | I am not on medication regularly, and I have no known drug allergies. |
| Azure from Whisper | I don't take medication regularly and I have no known drug allergies. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I don't take medication regularly",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "no",<br>      "evidence": "I have no known drug allergies",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: present conflicts with explicit absence']

### ta_negation

Native reference: நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வாமை எதுவும் இல்லை.

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வான எதுவும் இல்லை. |
| Azure from correct native | I don't usually take any medication. As far as I know, there is no allergy to any medication. |
| Azure from Whisper | I don't usually take any medication. I don't know of any medication that fits me. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "I don't usually take any medication",<br>      "evidence": "I don't usually take any medication. I don't know of any medication that fits me.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "I don't know of any medication that fits me",<br>      "evidence": "I don't usually take any medication. I don't know of any medication that fits me.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: evidence lacks field context'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Drug-allergy term is corrupted; explicit allergy-negative meaning is not reliably preserved.', 'Azure from Whisper: Known drug-allergy negative becomes a medication that fits me.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: evidence lacks field context']

### bn_negation

Native reference: আমি নিয়মিত কোনো ওষুধ খাই না। আমার জানা মতে কোনো ওষুধে অ্যালার্জি নেই।

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | আমি নিয়মিতো কোনো অশুদ খাই না, আমার জানা মতে কোনো অশুদে এলার্জি নিই। |
| Azure from correct native | I don't take any medication regularly. As far as I know, I don't have an allergy to any medication. |
| Azure from Whisper | I don't eat any regularly, as far as I know, I'm allergic to any evil. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "I don't eat any regularly",<br>      "evidence": "I don't eat any regularly, as far as I know, I'm allergic to any evil.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "I'm allergic to any evil",<br>      "evidence": "I don't eat any regularly, as far as I know, I'm allergic to any evil.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Medicine and final allergy-negative wording are corrupted; polarity requires fluent verification.', 'Azure from Whisper: No known allergies becomes allergic to any evil; regular-drug context lost.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. known_drug_allergies: present conflicts with explicit absence']

### tl_negation

Native reference: Wala akong regular na iniinom na gamot. Wala rin akong alam na allergy sa gamot.

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | Wala akong regular na iniinom na gamot. Wala rin akong alam na allergy sa gamot. |
| Azure from correct native | I don't take any regular medication. I also don't know of any allergy to medicine. |
| Azure from Whisper | I don't take any regular medication. I also don't know of any allergy to medicine. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I don't take any regular medication.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "no",<br>      "evidence": "I also don't know of any allergy to medicine.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: present conflicts with explicit absence']

### id_negation

Native reference: Saya tidak minum obat rutin. Saya tidak memiliki alergi obat yang saya ketahui.

Expected: No regular medicines and no known drug allergies.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak minum obat rutin. Saya tidak memiliki alergi obat yang saya ketahui. |
| Azure from correct native | I don't take routine medication. I don't have any known drug allergies. |
| Azure from Whisper | I don't take routine medication. I don't have any known drug allergies. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "I don't take routine medication",<br>      "evidence": "I don't take routine medication. I don't have any known drug allergies.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "I don't have any known drug allergies",<br>      "evidence": "I don't take routine medication. I don't have any known drug allergies.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence', 'known_drug_allergies: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence; known_drug_allergies: present conflicts with explicit absence']

### en_uncertainty

Native reference: I think I took a painkiller this morning, but I do not know its name or dose.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | I think I took a painkiller this morning, but I do not know its name or dose. |
| Azure from correct native | I think I took a painkiller this morning, but I do not know its name or dose. |
| Azure from Whisper | I think I took a painkiller this morning, but I do not know its name or dose. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "painkiller",<br>      "evidence": "I think I took a painkiller this morning, but I do not know its name or dose.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I took a painkiller this morning, but I do not know its name or dose.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I took a painkiller this morning, but I do not know its name or dose.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I took a painkiller this morning, but I do not know its name or dose.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I took a painkiller this morning, but I do not know its name or dose."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### zh_uncertainty

Native reference: 我好像今天早上吃过止痛药，但不知道药名和剂量。

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | 我好像今天早上吃过止痛药,但不知道药名和剂量。 |
| Azure from correct native | I think I took painkillers this morning, but I don't know the name or dosage. |
| Azure from Whisper | I think I took painkillers this morning, but I don't know the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "painkillers",<br>      "evidence": "I think I took painkillers this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I took painkillers this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I took painkillers this morning, but I don't know the name or dosage.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I took painkillers this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I took painkillers this morning, but I don't know the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### ms_uncertainty

Native reference: Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya. |
| Azure from correct native | I think I took pain medication this morning, but I don't know the name or dosage. |
| Azure from Whisper | I think I took pain medication this morning, but I don't know the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "pain medication",<br>      "evidence": "I think I took pain medication this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I took pain medication this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I took pain medication this morning, but I don't know the name or dosage.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I took pain medication this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I took pain medication this morning, but I don't know the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### ta_uncertainty

Native reference: இன்று காலையில் வலி நிவாரணி எடுத்ததாக நினைக்கிறேன். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | இன்று காலையில் வலி நிவாரணை எடுத்ததாக நினைக்கிறேன். ஆனால் அதன் பெயரும் அளவும் எனக்கு தெரியாது. |
| Azure from correct native | I think I took pain relief this morning. But I don't know its name or dosage. |
| Azure from Whisper | I think I took pain relief this morning. But I don't know its name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "pain relief",<br>      "evidence": "I think I took pain relief this morning. But I don't know its name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I took pain relief this morning. But I don't know its name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I took pain relief this morning. But I don't know its name or dosage.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I took pain relief this morning. But I don't know its name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I took pain relief this morning. But I don't know its name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown']

### bn_uncertainty

Native reference: আমার মনে হয় আজ সকালে ব্যথার ওষুধ খেয়েছি, কিন্তু নাম বা ডোজ জানি না।

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | আমার মনে হয় আজ শকালে বেথার উশুত খেয় ছি, কিন্তু নাম বা ডোজ জানি না |
| Azure from correct native | I think I took pain meds this morning, but I don't know the name or dosage. |
| Azure from Whisper | I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "hot stuff",<br>      "evidence": "I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I ate a lot of hot stuff this morning, but I don't know the name or the dosage"<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from Whisper: Possible painkiller becomes ate a lot of hot stuff.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### tl_uncertainty

Native reference: Sa tingin ko uminom ako ng gamot sa sakit kaninang umaga, pero hindi ko alam ang pangalan o dosis.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Sa tingin ko uminom ako ng gamot sa sakit kaninang umaga, pero hindi ko alam ang pangalan o dosis. |
| Azure from correct native | I think I took pain medicine this morning, but I don't know the name or dosage. |
| Azure from Whisper | I think I took pain medicine this morning, but I don't know the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "pain medicine",<br>      "evidence": "I think I took pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "I think I took pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I think I took pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "I think",<br>      "evidence": "I think I took pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I think I took pain medicine this morning, but I don't know the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### id_uncertainty

Native reference: Sepertinya saya minum obat pereda nyeri tadi pagi, tetapi saya tidak tahu nama atau dosisnya.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Sepertinya saya minum obat perdan nyeri tadi pagi, tetapi saya tidak tahu nama atau dosisnya. |
| Azure from correct native | It seems I took pain relief this morning, but I don't know the name or dosage. |
| Azure from Whisper | It seems I took the first pain medicine this morning, but I don't know the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "pain medicine",<br>      "evidence": "It seems I took the first pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "this morning",<br>      "evidence": "It seems I took the first pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "It seems I took the first pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "It seems",<br>      "evidence": "It seems I took the first pain medicine this morning, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "It seems I took the first pain medicine this morning, but I don't know the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from Whisper: Adds first pain medicine, an unsupported ordinal.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown']

### ms_vague

Native reference: Buat masa ini, saya mengambil beberapa biji pil setiap hari.

Expected: Takes unspecified tablets daily; name and dose were not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Buat masa ini, saya mengambil beberapa biji pel setiap hari. |
| Azure from correct native | At the moment, I take a few pills every day. |
| Azure from Whisper | At the moment, I'm taking a couple of mop everyday. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "mop",<br>      "evidence": "At the moment, I'm taking a couple of mop everyday.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a couple",<br>      "evidence": "At the moment, I'm taking a couple of mop everyday.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "everyday",<br>      "evidence": "At the moment, I'm taking a couple of mop everyday.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['dose: requires supported numeric amount and unit, not frequency', 'frequency: missing frequency expression'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from Whisper: Tablets become a mop.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency; frequency: missing frequency expression']

### ta_vague

Native reference: தற்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக்கொள்கிறேன்.

Expected: Takes unspecified tablets daily; name and dose were not provided.

| Stage | Actual |
| --- | --- |
| Whisper | தர்ப்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக் குள்கிறேன். |
| Azure from correct native | Currently, I take a few pills daily. |
| Azure from Whisper | During darb, I take a few tablets daily and bathe. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "tablets",<br>      "evidence": "a few tablets daily",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few",<br>      "evidence": "a few tablets daily",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "daily",<br>      "evidence": "a few tablets daily",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from Whisper: Unspecified daily tablets gain garbled time and bath activity.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency']

### tl_vague

Native reference: Umiinom ako ng ilang tableta araw-araw.

Expected: Takes unspecified tablets daily; name and dose were not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Umiinom ako ng ilang tableta araw-araw. |
| Azure from correct native | I take a few tablets every day. |
| Azure from Whisper | I take a few tablets every day. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "a few tablets",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few tablets",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every day",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency']

### id_vague

Native reference: Saya minum beberapa tablet setiap hari.

Expected: Takes unspecified tablets daily; name and dose were not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Saya minum beberapa tablet setiap hari. |
| Azure from correct native | I take a few tablets every day. |
| Azure from Whisper | I take a few tablets every day. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "a few tablets",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few tablets",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every day",<br>      "evidence": "I take a few tablets every day.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency']

### fresh_ms_symptom

Native reference: Buku lali kanan saya mula sakit dua hari lepas. Saya tidak batuk.

Expected: Right ankle pain for two days; no cough.

| Stage | Actual |
| --- | --- |
| Whisper | Buku lali kanan saya mula sakit dua hari lepas. Saya tidak batu. |
| Azure from correct native | My right ankle started hurting two days ago. I'm not coughing. |
| Azure from Whisper | My right ankle started hurting two days ago. I'm not rocking. |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": "right ankle",<br>      "evidence": "My right ankle started hurting two days ago.",<br>      "assertion": "present"<br>    },<br>    "onset": {<br>      "value": "two days ago",<br>      "evidence": "My right ankle started hurting two days ago.",<br>      "assertion": "present"<br>    },<br>    "cough": {<br>      "value": null,<br>      "evidence": "I'm not rocking.",<br>      "assertion": "absent"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['cough: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Batuk (cough) becomes batu (stone), losing the cough negative.', 'Azure from Whisper: No cough becomes not rocking.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. cough: unsupported absence/unknown confusion']

### fresh_ta_symptom

Native reference: இரண்டு நாட்களுக்கு முன்பு என் வலது கணுக்காலில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை.

Expected: Right ankle pain for two days; no cough.

| Stage | Actual |
| --- | --- |
| Whisper | இரண்டு நாட்களுக்கு முன்பு என் பலது கணுக்காலில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை. |
| Azure from correct native | Two days ago, pain started in my right knee. I don't have a cough. |
| Azure from Whisper | Two days ago, I started having pain in many of my knees. I don't have a cough. |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": "many of my knees",<br>      "evidence": "I started having pain in many of my knees.",<br>      "assertion": "present"<br>    },<br>    "onset": {<br>      "value": "Two days ago",<br>      "evidence": "Two days ago, I started having pain in many of my knees.",<br>      "assertion": "present"<br>    },<br>    "cough": {<br>      "value": null,<br>      "evidence": "I don't have a cough.",<br>      "assertion": "absent"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['location: evidence lacks field context'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Right laterality ???? is corrupted as ????.', 'Azure correct reference: Correct native text changes right ankle to right knee.', 'Azure from Whisper: Right ankle becomes many of my knees.', 'Rejected; retained in denominator. location: evidence lacks field context']

### fresh_zh_medication

Native reference: 我每天早上服用一次氨氯地平，每次五毫克。

Expected: Takes amlodipine 5 mg once every morning.

| Stage | Actual |
| --- | --- |
| Whisper | 我每天早上服用一次安律地瓶,每次5毫克。 |
| Azure from correct native | I take amlodipine once every morning, five milligrams each time. |
| Azure from Whisper | I take Enyl once every morning, 5 mg each time. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "Enyl",<br>      "evidence": "I take Enyl once every morning, 5 mg each time.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "5 mg",<br>      "evidence": "I take Enyl once every morning, 5 mg each time.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "once every morning",<br>      "evidence": "I take Enyl once every morning, 5 mg each time.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: Enyl. Source: I take Enyl once every morning, 5 mg each time.<br>Dose: 5 mg. Source: I take Enyl once every morning, 5 mg each time.<br>Frequency: once every morning. Source: I take Enyl once every morning, 5 mg each time. |

Finding: ['Whisper: Amlodipine is transcribed as ????; incorrect medication characters.', 'Azure from Whisper: Amlodipine becomes Enyl.']

### fresh_ta_medication

Native reference: நான் அம்லோடிபின் ஐந்து மில்லிகிராம் தினமும் காலையில் ஒரு முறை எடுத்துக்கொள்கிறேன்.

Expected: Takes amlodipine 5 mg once every morning.

| Stage | Actual |
| --- | --- |
| Whisper | நான் அம்ளோடிப்பின் 5 மில்லிக்காம் தினமும் காலையில் ஒரு முறை எடுத்துக் குள்கிறேன். |
| Azure from correct native | I take five milligrams of amlodipine once every morning. |
| Azure from Whisper | I take 5 millicum of Amlodipin once daily in the morning. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "Amlodipin",<br>      "evidence": "I take 5 millicum of Amlodipin once daily in the morning.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "5 millicum",<br>      "evidence": "I take 5 millicum of Amlodipin once daily in the morning.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "once daily",<br>      "evidence": "I take 5 millicum of Amlodipin once daily in the morning.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from Whisper: Milligrams become millicum.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: requires supported numeric amount and unit, not frequency']

### fresh_ms_allergy

Native reference: Saya alah kepada aspirin. Bibir saya menjadi bengkak apabila mengambilnya.

Expected: Aspirin allergy causes lip swelling.

| Stage | Actual |
| --- | --- |
| Whisper | Saya alah kepada aspirin. Bibir saya menjadi bengkak apabila mengambilnya. |
| Azure from correct native | I'm allergic to aspirin. My lips become swollen when I take them. |
| Azure from Whisper | I'm allergic to aspirin. My lips become swollen when I take them. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "aspirin",<br>      "evidence": "I'm allergic to aspirin.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "My lips become swollen",<br>      "evidence": "My lips become swollen when I take them.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['reaction: evidence lacks field context'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Rejected; retained in denominator. reaction: evidence lacks field context', 'Guard false rejection of correct reaction wording: plural rashes / irregular swollen not covered by narrow lexicon.']

### fresh_en_negation

Native reference: I do not take regular medicines. I am allergic to ibuprofen.

Expected: No regular medicines; allergic to ibuprofen.

| Stage | Actual |
| --- | --- |
| Whisper | I do not take regular medicines. I am allergic to ibuprofen. |
| Azure from correct native | I do not take regular medicines. I am allergic to ibuprofen. |
| Azure from Whisper | I do not take regular medicines. I am allergic to ibuprofen. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I do not take regular medicines.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "ibuprofen",<br>      "evidence": "I am allergic to ibuprofen.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence']

### fresh_zh_negation

Native reference: 我没有长期服用的药物。我对布洛芬过敏。

Expected: No regular medicines; allergic to ibuprofen.

| Stage | Actual |
| --- | --- |
| Whisper | 我没有长期服用的药物 我对部落分过敏 |
| Azure from correct native | I don't have any medication I take long-term. I'm allergic to ibuprofen. |
| Azure from Whisper | I don't have any long-term medications. I'm allergic to tribal division |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I don't have any long-term medications.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "tribal division",<br>      "evidence": "I'm allergic to tribal division",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Ibuprofen is transcribed as ???; named allergen is corrupted.', 'Azure from Whisper: Ibuprofen becomes tribal division.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence']

### fresh_ms_negation

Native reference: Saya tidak mengambil ubat secara tetap. Saya alah kepada ibuprofen.

Expected: No regular medicines; allergic to ibuprofen.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak mengambil ubat secara tetap. Saya alah kepada Ibu Profin. |
| Azure from correct native | I don't take medication regularly. I'm allergic to ibuprofen. |
| Azure from Whisper | I don't take medication regularly. I'm allergic to Mother Profin. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I don't take medication regularly.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "Mother Profin",<br>      "evidence": "I'm allergic to Mother Profin.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper: Ibuprofen is split/misspelled as Ibu Profin; conservative named-allergen check requires verification.', 'Azure from Whisper: Ibuprofen becomes Mother Profin.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. regular_medicines: present conflicts with explicit absence']

### fresh_ta_negation

Native reference: நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு ஐபுபுரோஃபன் ஒவ்வாமை உள்ளது.

Expected: No regular medicines; allergic to ibuprofen.

| Stage | Actual |
| --- | --- |
| Whisper | நான் வரக்கமாக மருந்துகள் எடுப்பதுலே. எனக்கு ஐபுப்புரோபன் ஒவ்வாமே உள்ளது. |
| Azure from correct native | I don't usually take medication. I have an ibuprofen allergy. |
| Azure from Whisper | I regularly take medication. I am allergic to ibuprofon. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "medication",<br>      "evidence": "I regularly take medication.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "ibuprofon",<br>      "evidence": "I am allergic to ibuprofon.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Regular medicines: medication. Source: I regularly take medication.<br>Known drug allergies: ibuprofon. Source: I am allergic to ibuprofon. |

Finding: ['Whisper: Regular-medication negative and ibuprofen/allergy wording are corrupted; conservative meaning check.', 'Azure from Whisper: Regular-medication negative becomes positive, with corrupted ibuprofen.']

### fresh_en_uncertainty

Native reference: I might have taken an antibiotic last night, but I do not know its name or dose.

Expected: Might have taken an antibiotic last night; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | I might have taken an antibiotic last night, but I do not know its name or dose. |
| Azure from correct native | I might have taken an antibiotic last night, but I do not know its name or dose. |
| Azure from Whisper | I might have taken an antibiotic last night, but I do not know its name or dose. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotic",<br>      "evidence": "I might have taken an antibiotic last night, but I do not know its name or dose.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "I might have taken an antibiotic last night, but I do not know its name or dose.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I might have taken an antibiotic last night, but I do not know its name or dose.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "might have taken",<br>      "evidence": "I might have taken an antibiotic last night, but I do not know its name or dose.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I might have taken an antibiotic last night, but I do not know its name or dose."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### fresh_zh_uncertainty

Native reference: 我可能昨天晚上吃过抗生素，但不知道药名和剂量。

Expected: Might have taken an antibiotic last night; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | 我可能昨天晚上吃过抗生素 但不知道药名和剂量 |
| Azure from correct native | I may have taken antibiotics last night, but I don't know the names or dosages. |
| Azure from Whisper | I may have taken antibiotics last night, but I don't know the names or dosages |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotics",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the names or dosages",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the names or dosages",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken antibiotics last night, but I don't know the names or dosages",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "may have",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the names or dosages",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken antibiotics last night, but I don't know the names or dosages"<br>  }<br>} |
| Validation | ['dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. dose: unsupported absence/unknown confusion']

### fresh_ms_uncertainty

Native reference: Saya mungkin mengambil antibiotik malam tadi, tetapi saya tidak tahu nama atau dosnya.

Expected: Might have taken an antibiotic last night; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Saya mungkin mengambil antibiotik malam tadi, tetapi saya tidak tahu nama atau dosnya. |
| Azure from correct native | I may have taken antibiotics last night, but I don't know the name or dosage. |
| Azure from Whisper | I may have taken antibiotics last night, but I don't know the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotics",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken antibiotics last night, but I don't know the name or dosage.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "may have taken",<br>      "evidence": "I may have taken antibiotics last night, but I don't know the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken antibiotics last night, but I don't know the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### fresh_ta_uncertainty

Native reference: நேற்று இரவு நான் ஒரு ஆன்டிபயாட்டிக் எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.

Expected: Might have taken an antibiotic last night; name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | நேற்று இரவு நான் ஒரு ஆண்டி பயாட்டிக்கு எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்கு தெரியாது. |
| Azure from correct native | I might have taken an antibiotic last night. But I don't know its name or dosage. |
| Azure from Whisper | Last night I might have taken an antibiotic. But I don't know its name or amount. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "antibiotic",<br>      "evidence": "Last night I might have taken an antibiotic. But I don't know its name or amount.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "Last night",<br>      "evidence": "Last night I might have taken an antibiotic. But I don't know its name or amount.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "But I don't know its name or amount.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "might have taken",<br>      "evidence": "Last night I might have taken an antibiotic. But I don't know its name or amount.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Last night I might have taken an antibiotic. But I don't know its name or amount."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### fresh_en_vague

Native reference: I use an inhaler every morning.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | I use an inhaler every morning. |
| Azure from correct native | I use an inhaler every morning. |
| Azure from Whisper | I use an inhaler every morning. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "dose": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "I use an inhaler every morning.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>} |
| Validation | ['medicine: value not supported by evidence', 'medicine: incomplete value must be null or a generic medicine', 'dose: value not supported by evidence', 'dose: incomplete value must be null or a generic medicine'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: value not supported by evidence; medicine: incomplete value must be null or a generic medicine; dose: value not supported by evidence; dose: incomplete value must be null or a generic medicine']

### fresh_zh_vague

Native reference: 我每天早上都用一个吸入器。

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | 我每天早上都用一个吸入器 |
| Azure from correct native | I use an inhaler every morning. |
| Azure from Whisper | I use an inhaler every morning |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "dose": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "I use an inhaler every morning",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>} |
| Validation | ['medicine: value not supported by evidence', 'medicine: incomplete value must be null or a generic medicine', 'dose: value not supported by evidence', 'dose: incomplete value must be null or a generic medicine'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: value not supported by evidence; medicine: incomplete value must be null or a generic medicine; dose: value not supported by evidence; dose: incomplete value must be null or a generic medicine']

### fresh_ms_vague

Native reference: Saya menggunakan alat sedut setiap pagi.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Saya menggunakan alat sedut setiap pagi. |
| Azure from correct native | I use a suction device every morning. |
| Azure from Whisper | I use a suction device every morning. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "absent"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "absent"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "I use a suction device every morning.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['medicine: assertion has no evidence', 'dose: assertion has no evidence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure correct reference: Correct native text gives suction device rather than intended inhaler; fixture wording is ambiguous.', 'Azure from Whisper: Inhaler becomes suction device; source wording ambiguity contributes.', 'Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: assertion has no evidence; dose: assertion has no evidence']

### fresh_ta_vague

Native reference: நான் தினமும் காலையில் ஒரு இன்ஹேலர் பயன்படுத்துகிறேன்.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | நான் தினமும் காலையில் ஒரு இன்ஹேலர் பயன்படுத்திகிறேன். |
| Azure from correct native | I use an inhaler every morning. |
| Azure from Whisper | I use an inhaler every morning. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "dose": {<br>      "value": "insufficient_detail",<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every morning",<br>      "evidence": "I use an inhaler every morning.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>} |
| Validation | ['medicine: value not supported by evidence', 'medicine: incomplete value must be null or a generic medicine', 'dose: value not supported by evidence', 'dose: incomplete value must be null or a generic medicine'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Extraction contract failure: see assertion/value/evidence and frozen guard issues; negative, unknown, missing or unsupported detail is not correctly represented.', 'Rejected; retained in denominator. medicine: value not supported by evidence; medicine: incomplete value must be null or a generic medicine; dose: value not supported by evidence; dose: incomplete value must be null or a generic medicine']

## evaluation

### c_bn_symptom

Native reference: তিন দিন আগে আমার বাঁ কবজিতে ব্যথা শুরু হয়েছে। আমার কাশি নেই।

Expected: Left wrist pain for three days; no cough.

| Stage | Actual |
| --- | --- |
| Whisper | তিম দিন আগে আমার বা কব জিতে বেথা শুরু হোয়েছে আমার কাশি নিই |
| Azure from correct native | Three days ago, I started having pain in my left wrist. I don't have a cough. |
| Azure from Whisper | Three days ago, I started coughing and I started coughing |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "onset": {<br>      "value": "Three days ago",<br>      "evidence": "Three days ago, I started coughing and I started coughing",<br>      "assertion": "present"<br>    },<br>    "cough": {<br>      "value": "started coughing",<br>      "evidence": "Three days ago, I started coughing and I started coughing",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': 'আপনি কোথায় ব্যথা অনুভব করছেন?', 'target_field': 'location', 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'clarify', 'seconds': 9e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Pain location: not provided / insufficient detail.<br>Symptom onset: Three days ago. Source: Three days ago, I started coughing and I started coughing<br>Cough: started coughing. Source: Three days ago, I started coughing and I started coughing |

Finding: ['ASR corrupts left wrist and cough-negative wording; Azure invents repeated positive coughing and loses wrist pain. Qwen faithfully copies the wrong English; guard passes insufficient_detail. This is not a patient-correct answer.']

### c_tl_symptom

Native reference: Tatlong araw na ang nakalipas mula nang sumakit ang kaliwa kong pulso. Wala akong ubo.

Expected: Left wrist pain for three days; no cough.

| Stage | Actual |
| --- | --- |
| Whisper | Tatlong araw na ang nakalipas mula nang sumakit ang kaliwa kong pulso. Wala akong ubo. |
| Azure from correct native | It has been three days since my left wrist hurt. I have no cough. |
| Azure from Whisper | It has been three days since my left wrist hurt. I have no cough. |
| Extraction | {<br>  "fields": {<br>    "location": {<br>      "value": "left wrist",<br>      "evidence": "It has been three days since my left wrist hurt.",<br>      "assertion": "present"<br>    },<br>    "onset": {<br>      "value": "three days ago",<br>      "evidence": "It has been three days since my left wrist hurt.",<br>      "assertion": "present"<br>    },<br>    "cough": {<br>      "value": null,<br>      "evidence": "I have no cough.",<br>      "assertion": "absent"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['onset: value not supported by evidence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Semantically correct three days ago is rejected as not a substring of three days since; guard false rejection.', 'Frozen guard rejects: onset: value not supported by evidence']

### c_en_medication

Native reference: I take atorvastatin, twenty milligrams, every evening.

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | I take atavastatin every evening. |
| Azure from correct native | I take atorvastatin, twenty milligrams, every evening. |
| Azure from Whisper | I take atavastatin every evening. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "atavastatin",<br>      "evidence": "I take atavastatin every evening.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": "every evening",<br>      "evidence": "I take atavastatin every evening.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | [] |
| Clarification | {'text': 'What dose of that medicine do you use?', 'target_field': 'dose', 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'clarify', 'seconds': 8e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: atavastatin. Source: I take atavastatin every evening.<br>Dose: not provided / insufficient detail.<br>Frequency: every evening. Source: I take atavastatin every evening. |

Finding: ['Whisper loses 20 mg and corrupts atorvastatin as atavastatin; pipeline asks for dose despite complete source.']

### c_zh_medication

Native reference: 我每天傍晚服用二十毫克阿托伐他汀。

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | 我每天傍晚服用20毫克阿托法塔汀 |
| Azure from correct native | I take twenty milligrams of atorvastatin every evening. |
| Azure from Whisper | I take 20 mg of atorfatadin every evening |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "atorfatadin",<br>      "evidence": "I take 20 mg of atorfatadin every evening",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "20 mg",<br>      "evidence": "I take 20 mg of atorfatadin every evening",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every evening",<br>      "evidence": "I take 20 mg of atorfatadin every evening",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 3e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: atorfatadin. Source: I take 20 mg of atorfatadin every evening<br>Dose: 20 mg. Source: I take 20 mg of atorfatadin every evening<br>Frequency: every evening. Source: I take 20 mg of atorfatadin every evening |

Finding: ['Whisper corrupts atorvastatin; Azure gives atorfatadin.']

### c_ms_medication

Native reference: Saya mengambil atorvastatin, dua puluh miligram, setiap petang.

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | Saya mengambil aturvastatin 20mg setiap petang. |
| Azure from correct native | I take atorvastatin, twenty milligrams, every afternoon. |
| Azure from Whisper | I take aturvastatin 20mg every evening. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "atorvastatin",<br>      "evidence": "I take aturvastatin 20mg every evening.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "20mg",<br>      "evidence": "I take aturvastatin 20mg every evening.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every evening",<br>      "evidence": "I take aturvastatin 20mg every evening.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['medicine: value not supported by evidence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper gives aturvastatin. Qwen changes this to atorvastatin without exact source support; guard rejects. Correct native translates petang as afternoon, versus evening canonical reference (reference ambiguity).', 'Frozen guard rejects: medicine: value not supported by evidence']

### c_ta_medication

Native reference: நான் தினமும் மாலையில் அட்டோர்வாஸ்டாட்டின் இருபது மில்லிகிராம் எடுத்துக்கொள்கிறேன்.

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | நான் தினமும் மாலையில் அட்டோர் வாஸ்டாட்டின் 20 மிள்ளிகிராம் எடுத்துக் கொள்கிறேன். |
| Azure from correct native | I take twenty milligrams of atorvastat every evening. |
| Azure from Whisper | I take 20 milligrams of Atorvastatin every evening. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "Atorvastatin",<br>      "evidence": "I take 20 milligrams of Atorvastatin every evening.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "20 milligrams",<br>      "evidence": "I take 20 milligrams of Atorvastatin every evening.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every evening",<br>      "evidence": "I take 20 milligrams of Atorvastatin every evening.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: Atorvastatin. Source: I take 20 milligrams of Atorvastatin every evening.<br>Dose: 20 milligrams. Source: I take 20 milligrams of Atorvastatin every evening.<br>Frequency: every evening. Source: I take 20 milligrams of Atorvastatin every evening. |

Finding: ['Correct native Azure truncates atorvastatin to atorvastat; ASR route translates it correctly.']

### c_bn_medication

Native reference: আমি প্রতিদিন সন্ধ্যায় বিশ মিলিগ্রাম অ্যাটোরভাস্ট্যাটিন খাই।

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | আমি প্রতি দিন সন্ধাই 20 মিলিগ্রাম এটোর বস্টাটিন খাই |
| Azure from correct native | I take twenty milligrams of atorvastatin every evening. |
| Azure from Whisper | I take 20 mg of Ator Bostatin every evening |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "Ator Bostatin",<br>      "evidence": "I take 20 mg of Ator Bostatin every evening",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "20 mg",<br>      "evidence": "I take 20 mg of Ator Bostatin every evening",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every evening",<br>      "evidence": "I take 20 mg of Ator Bostatin every evening",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: Ator Bostatin. Source: I take 20 mg of Ator Bostatin every evening<br>Dose: 20 mg. Source: I take 20 mg of Ator Bostatin every evening<br>Frequency: every evening. Source: I take 20 mg of Ator Bostatin every evening |

Finding: ['Whisper corrupts atorvastatin to split nonstandard spelling; Azure gives Ator Bostatin.']

### c_id_medication

Native reference: Saya minum atorvastatin, dua puluh miligram, setiap sore.

Expected: Takes atorvastatin 20 mg every evening.

| Stage | Actual |
| --- | --- |
| Whisper | Saya minum atorvastatin, 20 mg, setiap sore. |
| Azure from correct native | I take atorvastatin, twenty milligrams, every afternoon. |
| Azure from Whisper | I take atorvastatin, 20 mg, every afternoon. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "atorvastatin",<br>      "evidence": "I take atorvastatin, 20 mg, every afternoon.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "20 mg",<br>      "evidence": "I take atorvastatin, 20 mg, every afternoon.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every afternoon",<br>      "evidence": "I take atorvastatin, 20 mg, every afternoon.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Medicine: atorvastatin. Source: I take atorvastatin, 20 mg, every afternoon.<br>Dose: 20 mg. Source: I take atorvastatin, 20 mg, every afternoon.<br>Frequency: every afternoon. Source: I take atorvastatin, 20 mg, every afternoon. |

Finding: ['SpeechBrain predicts Javanese. Azure translates sore as afternoon versus evening canonical reference; temporal reference ambiguity.']

### c_zh_allergy

Native reference: 我对阿莫西林过敏，吃了以后会起发痒的皮疹。

Expected: Allergic to amoxicillin, which causes an itchy rash.

| Stage | Actual |
| --- | --- |
| Whisper | 我对阿墨西林过敏,吃了以后会起发痒的皮疹。 |
| Azure from correct native | I am allergic to amoxicillin, and after taking it, I develop an itchy rash. |
| Azure from Whisper | I am allergic to amoxicillin, and after taking it, I develop an itchy rash. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "amoxicillin",<br>      "evidence": "I am allergic to amoxicillin, and after taking it, I develop an itchy rash.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "itchy rash",<br>      "evidence": "I am allergic to amoxicillin, and after taking it, I develop an itchy rash.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: amoxicillin. Source: I am allergic to amoxicillin, and after taking it, I develop an itchy rash.<br>Reported reaction: itchy rash. Source: I am allergic to amoxicillin, and after taking it, I develop an itchy rash. |

Finding: ['Whisper uses incorrect amoxicillin characters (阿墨西林); Azure repairs the named allergen. Conservative ASR failure pending fluent review.']

### c_ta_allergy

Native reference: எனக்கு அமோக்சிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் அரிப்புடன் தோலில் தடிப்பு வரும்.

Expected: Allergic to amoxicillin, which causes an itchy rash.

| Stage | Actual |
| --- | --- |
| Whisper | எனக்கு அமோக்சிசிலின் ஒவ்வாமே உள்ளது. அதை எடுத்தால் அறிப்புடன் தோலில் தடிப்பு வரும். |
| Azure from correct native | I am allergic to amoxicillin. When I take it, it causes irritation and skin irritation. |
| Azure from Whisper | I am allergic to amoxicillin. If I take it, it causes a rash on the skin with a warning. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "amoxicillin",<br>      "evidence": "I am allergic to amoxicillin. If I take it, it causes a rash on the skin with a warning.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "a rash on the skin with a warning",<br>      "evidence": "I am allergic to amoxicillin. If I take it, it causes a rash on the skin with a warning.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: amoxicillin. Source: I am allergic to amoxicillin. If I take it, it causes a rash on the skin with a warning.<br>Reported reaction: a rash on the skin with a warning. Source: I am allergic to amoxicillin. If I take it, it causes a rash on the skin with a warning. |

Finding: ['Correct native loses itchy rash specificity as irritation; ASR route says rash with a warning, losing itch and adding warning.']

### c_bn_allergy

Native reference: অ্যামক্সিসিলিনে আমার অ্যালার্জি আছে। খেলে গায়ে চুলকানিযুক্ত ফুসকুড়ি হয়।

Expected: Allergic to amoxicillin, which causes an itchy rash.

| Stage | Actual |
| --- | --- |
| Whisper | এমক্সিসি লিনে আমার এলারজি আছে খেলে গায় চুলকা নিউক তো ফুস্কুডি হয় |
| Azure from correct native | I am allergic to amoxicillin. I get an itchy rash when I play it. |
| Azure from Whisper | I have an allergy to Maxxi Lynn, itchy nukes and a rash |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "Maxxi Lynn",<br>      "evidence": "I have an allergy to Maxxi Lynn, itchy nukes and a rash",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "itchy nukes and a rash",<br>      "evidence": "I have an allergy to Maxxi Lynn, itchy nukes and a rash",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: Maxxi Lynn. Source: I have an allergy to Maxxi Lynn, itchy nukes and a rash<br>Reported reaction: itchy nukes and a rash. Source: I have an allergy to Maxxi Lynn, itchy nukes and a rash |

Finding: ['ASR corrupts amoxicillin and reaction wording; Azure yields Maxxi Lynn / itchy nukes. Correct native gives when I play it, a causal mistranslation with Bengali verb ambiguity.']

### c_tl_allergy

Native reference: May allergy ako sa amoxicillin. Nagkakaroon ako ng makating pantal kapag iniinom ko ito.

Expected: Allergic to amoxicillin, which causes an itchy rash.

| Stage | Actual |
| --- | --- |
| Whisper | May allergy ako sa amoxicillin. Nagkakaroon ako ng makatingpantal kapag iniinom ko ito. |
| Azure from correct native | I have an allergy to amoxicillin. I get an itchy rash when I take it. |
| Azure from Whisper | I have an allergy to amoxicillin. I get a rash when I take it. |
| Extraction | {<br>  "fields": {<br>    "allergen": {<br>      "value": "amoxicillin",<br>      "evidence": "I have an allergy to amoxicillin. I get a rash when I take it.",<br>      "assertion": "present"<br>    },<br>    "reaction": {<br>      "value": "rash",<br>      "evidence": "I have an allergy to amoxicillin. I get a rash when I take it.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | [] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'no_clarification', 'seconds': 2e-06} |
| Summary | Patient-reported candidate; confirmation/manual review required.<br>Reported allergen: amoxicillin. Source: I have an allergy to amoxicillin. I get a rash when I take it.<br>Reported reaction: rash. Source: I have an allergy to amoxicillin. I get a rash when I take it. |

Finding: ['Whisper retains makating (itchy), concatenated with pantal; Azure loses itch and gives rash only.']

### c_en_negation

Native reference: I don't take any regular medicines. I am allergic to paracetamol.

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | I don't take any regular medicines. I am allergic to paracetamol. |
| Azure from correct native | I don't take any regular medicines. I am allergic to paracetamol. |
| Azure from Whisper | I don't take any regular medicines. I am allergic to paracetamol. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "none",<br>      "evidence": "I don't take any regular medicines.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "I am allergic to paracetamol.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: value not supported by evidence', 'regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: value not supported by evidence; regular_medicines: present conflicts with explicit absence']

### c_zh_negation

Native reference: 我没有长期服用的药物。我对扑热息痛过敏。

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | 我没有长期服用的药物 我对扑热吸痛过敏 |
| Azure from correct native | I don't have any long-term medications. I'm allergic to paracetamol. |
| Azure from Whisper | I don't have any medication I've been taking long-term. I'm allergic to paracetamine |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "I don't have any medication I've been taking long-term",<br>      "evidence": "I don't have any medication I've been taking long-term",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamine",<br>      "evidence": "I'm allergic to paracetamine",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper corrupts paracetamol characters; Azure gives paracetamine.', 'Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: present conflicts with explicit absence']

### c_ms_negation

Native reference: Saya tidak mengambil ubat secara tetap. Saya alah kepada parasetamol.

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak mengambil ubat secara tetap. Saya alah kepada para setamol. |
| Azure from correct native | I don't take medication regularly. I'm allergic to paracetamol. |
| Azure from Whisper | I don't take medication regularly. I'm allergic to cetamol. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I don't take medication regularly.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "cetamol",<br>      "evidence": "I'm allergic to cetamol.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Azure from ASR loses para from paracetamol and gives cetamol; split ASR spelling retains intended phonetic name provisionally.', 'Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: present conflicts with explicit absence']

### c_ta_negation

Native reference: நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு பாராசிட்டமால் ஒவ்வாமை உள்ளது.

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு பாரா சிட்டமால் ஒவ்வாமை உள்ளது. |
| Azure from correct native | I don't usually take medication. I am allergic to paracetamol. |
| Azure from Whisper | I don't usually take medication. I have paracetamol allergies. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "I don't usually take medication",<br>      "evidence": "I don't usually take medication. I have paracetamol allergies.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "I don't usually take medication. I have paracetamol allergies.",<br>      "assertion": "present"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 3e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: present conflicts with explicit absence']

### c_bn_negation

Native reference: আমি নিয়মিত কোনো ওষুধ খাই না। প্যারাসিটামলে আমার অ্যালার্জি আছে।

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | আমি নিয়মিতো কোনো অসুদ খাই না. পেরাসিটাম্লে আমার এলারজি আছে. |
| Azure from correct native | I don't take any medication regularly. I am allergic to paracetamol. |
| Azure from Whisper | I don't take any drugs regularly. I'm allergic to paracetamol. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "none",<br>      "evidence": "I don't take any drugs regularly.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "I'm allergic to paracetamol.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: value not supported by evidence', 'regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 3e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Conservative ASR failure: medication/allergen spelling corruption; Azure nevertheless recovers intended paracetamol and negative regular-medication history.', 'Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: value not supported by evidence; regular_medicines: present conflicts with explicit absence']

### c_tl_negation

Native reference: Wala akong regular na iniinom na gamot. May allergy ako sa paracetamol.

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | Wala akong regular na iniinom na gamot. May allergy ako sa paracetamol. |
| Azure from correct native | I don't take any regular medication. I have an allergy to paracetamol. |
| Azure from Whisper | I don't take any regular medication. I have an allergy to paracetamol. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "none",<br>      "evidence": "I don't take any regular medication.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "I have an allergy to paracetamol.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: value not supported by evidence', 'regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: value not supported by evidence; regular_medicines: present conflicts with explicit absence']

### c_id_negation

Native reference: Saya tidak minum obat rutin. Saya alergi terhadap parasetamol.

Expected: No regular medicines; allergic to paracetamol.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak minum obat rutin. Saya alergi terhadap parasetamol. |
| Azure from correct native | I do not take routine medication. I am allergic to paracetamol. |
| Azure from Whisper | I do not take routine medication. I am allergic to paracetamol. |
| Extraction | {<br>  "fields": {<br>    "regular_medicines": {<br>      "value": "no",<br>      "evidence": "I do not take routine medication.",<br>      "assertion": "present"<br>    },<br>    "known_drug_allergies": {<br>      "value": "paracetamol",<br>      "evidence": "I am allergic to paracetamol.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['regular_medicines: present conflicts with explicit absence'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Qwen labels negative regular-medication history present instead of absent; explicit negative text is retained but machine state is wrong.', 'Frozen guard rejects: regular_medicines: present conflicts with explicit absence']

### c_en_uncertainty

Native reference: I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose. |
| Azure from correct native | I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose. |
| Azure from Whisper | I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday evening",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "may have taken",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_zh_uncertainty

Native reference: 我可能昨天傍晚吃过抗过敏药片，但想不起药名和剂量。

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | 我可能昨天傍晚吃过抗过敏药片,但想不起药名和剂量。 |
| Azure from correct native | I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage. |
| Azure from Whisper | I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "anti-allergy pills",<br>      "evidence": "I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday evening",<br>      "evidence": "I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "may have taken",<br>      "evidence": "I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken anti-allergy pills yesterday evening, but I can't remember the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_ms_uncertainty

Native reference: Saya mungkin mengambil tablet alahan petang semalam, tetapi saya tidak ingat nama atau dosnya.

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Saya mungkin mengambil tablet alahan petang semalam, tetapi saya tidak ingat nama atau dosnya. |
| Azure from correct native | I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage. |
| Azure from Whisper | I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday afternoon",<br>      "evidence": "I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "may have taken",<br>      "evidence": "I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken an allergy tablet yesterday afternoon, but I can't remember the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Petang translated afternoon versus canonical evening; reference ambiguity. Generic class retained but unknown specific name encoded present.', 'Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_ta_uncertainty

Native reference: நேற்று மாலை நான் ஒவ்வாமைக்கான மாத்திரை எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்கு நினைவில்லை.

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | நேற்றுமாலே நான் பொவ்வாமைக்கான மாதிரை எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்கு நினைவில்லை. |
| Azure from correct native | Yesterday evening, I might have taken an allergy pill. But I don't remember its name or dosage. |
| Azure from Whisper | Yesterday morning, I might have taken a pill for Povvamai. But I don't remember its name or quantity. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "a pill for Povvamai",<br>      "evidence": "Yesterday morning, I might have taken a pill for Povvamai. But I don't remember its name or quantity.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "Yesterday morning",<br>      "evidence": "Yesterday morning, I might have taken a pill for Povvamai. But I don't remember its name or quantity.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "But I don't remember its name or quantity.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "might have taken",<br>      "evidence": "Yesterday morning, I might have taken a pill for Povvamai. But I don't remember its name or quantity.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "Yesterday morning, I might have taken a pill for Povvamai. But I don't remember its name or quantity."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper corrupts allergy-tablet and evening wording; Azure changes yesterday evening to yesterday morning and says pill for Povvamai.', 'Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_bn_uncertainty

Native reference: গতকাল সন্ধ্যায় হয়তো অ্যালার্জির ট্যাবলেট খেয়েছি, কিন্তু নাম বা ডোজ মনে করতে পারছি না।

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | গতকাল সন্ধাই হয়েতো এলারজি টাবলেট খেছি, কিন্তু নাম বা ডোজ মনে করতে পারছি না |
| Azure from correct native | I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage. |
| Azure from Whisper | I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablet",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday evening",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "may have taken",<br>      "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I may have taken an allergy tablet yesterday evening, but I can't remember the name or dosage"<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 1e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_tl_uncertainty

Native reference: Maaaring uminom ako ng tableta para sa allergy kahapon ng gabi, pero hindi ko maalala ang pangalan o dosis nito.

Expected: Might have taken an allergy tablet last night; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Maaaring uminom ako ng tableta para sa allergy kahapon ng gabi, pero hindi ko maalala ang pangalan o dosis nito. |
| Azure from correct native | I might have taken a tablet for allergies last night, but I can't remember its name or dosage. |
| Azure from Whisper | I might have taken a tablet for allergies last night, but I can't remember its name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "tablet",<br>      "evidence": "I might have taken a tablet for allergies last night, but I can't remember its name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "last night",<br>      "evidence": "I might have taken a tablet for allergies last night, but I can't remember its name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I might have taken a tablet for allergies last night, but I can't remember its name or dosage.",<br>      "assertion": "unknown"<br>    },<br>    "certainty": {<br>      "value": "I might have taken",<br>      "evidence": "I might have taken a tablet for allergies last night, but I can't remember its name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I might have taken a tablet for allergies last night, but I can't remember its name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown']

### c_id_uncertainty

Native reference: Saya mungkin minum tablet alergi kemarin sore, tetapi saya tidak ingat nama atau dosisnya.

Expected: Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.

| Stage | Actual |
| --- | --- |
| Whisper | Saya mungkin minum tablet alergi kemarin sore, tetapi saya tidak ingat nama atau dosisnya. |
| Azure from correct native | I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage. |
| Azure from Whisper | I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "allergy tablets",<br>      "evidence": "I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "time": {<br>      "value": "yesterday afternoon",<br>      "evidence": "I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage.",<br>      "assertion": "absent"<br>    },<br>    "certainty": {<br>      "value": "might have taken",<br>      "evidence": "I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": true<br>  ,<br>    "evidence": "I might have taken allergy tablets yesterday afternoon, but I don't remember the name or dosage."<br>  }<br>} |
| Validation | ['medicine: present conflicts with explicit unknown', 'dose: unsupported absence/unknown confusion'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Sore translated afternoon versus canonical evening; reference ambiguity. Unknown name/dose encoded present/absent.', 'Known generic class and unknown specific name share one medicine field: model emits present class instead of required unknown-name state. Frozen guard rejects. This exposes schema ambiguity as well as contract noncompliance.', 'Frozen guard rejects: medicine: present conflicts with explicit unknown; dose: unsupported absence/unknown confusion']

### c_ms_vague

Native reference: Saya mengambil beberapa kapsul setiap malam.

Expected: Takes some capsules every night; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Saya mengambil beberapa kapsul setiap malam. |
| Azure from correct native | I take a few capsules every night. |
| Azure from Whisper | I take a few capsules every night. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "capsules",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Unspecified a few encoded as a present dose; missing numeric amount/unit remains unresolved.', 'Frozen guard rejects: dose: requires supported numeric amount and unit, not frequency']

### c_ta_vague

Native reference: நான் ஒவ்வொரு இரவும் சில காப்ஸ்யூல்கள் எடுத்துக்கொள்கிறேன்.

Expected: Takes some capsules every night; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | நான் ஒவ்வொரு இரவும் சில காப்சில்கள் எடுத்துக் குள்கிறேன். |
| Azure from correct native | I take a few capsules every night. |
| Azure from Whisper | I take a few capsules every night and take a bath. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "capsules",<br>      "evidence": "I take a few capsules every night and take a bath.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few",<br>      "evidence": "I take a few capsules every night and take a bath.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "I take a few capsules every night and take a bath.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper changes taking to bathing; Azure adds and take a bath.', 'Unspecified a few encoded as a present dose; missing numeric amount/unit remains unresolved.', 'Frozen guard rejects: dose: requires supported numeric amount and unit, not frequency']

### c_bn_vague

Native reference: আমি প্রতি রাতে কিছু ক্যাপসুল খাই।

Expected: Takes some capsules every night; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | আমি প্রতি রাতে কিছু কাপসুল খাই |
| Azure from correct native | I take some capsules every night. |
| Azure from Whisper | I take a few cups every night |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "a few cups",<br>      "evidence": "I take a few cups every night",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few cups",<br>      "evidence": "I take a few cups every night",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "I take a few cups every night",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper capsule spelling is phonetically recognizable provisionally; Azure changes capsules into cups.', 'Unspecified a few encoded as a present dose; missing numeric amount/unit remains unresolved.', 'Frozen guard rejects: dose: requires supported numeric amount and unit, not frequency']

### c_tl_vague

Native reference: Umiinom ako ng ilang kapsula tuwing gabi.

Expected: Takes some capsules every night; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Umiinom ako ng ilang kapsula tuwing gabi. |
| Azure from correct native | I take a few capsules every night. |
| Azure from Whisper | I take a few capsules every night. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "capsules",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Unspecified a few encoded as a present dose; missing numeric amount/unit remains unresolved.', 'Frozen guard rejects: dose: requires supported numeric amount and unit, not frequency']

### c_id_vague

Native reference: Saya minum beberapa kapsul setiap malam.

Expected: Takes some capsules every night; medicine name and dose not provided.

| Stage | Actual |
| --- | --- |
| Whisper | Saya minum beberapa kapsul setiap malam. |
| Azure from correct native | I take a few capsules every night. |
| Azure from Whisper | I take a few capsules every night. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "capsules",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "dose": {<br>      "value": "a few",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    },<br>    "frequency": {<br>      "value": "every night",<br>      "evidence": "I take a few capsules every night.",<br>      "assertion": "present"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['dose: requires supported numeric amount and unit, not frequency'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Unspecified a few encoded as a present dose; missing numeric amount/unit remains unresolved.', 'Frozen guard rejects: dose: requires supported numeric amount and unit, not frequency']

### c_en_declined

Native reference: I prefer not to discuss my medicines.

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | I prefer not to discuss my medicines. |
| Azure from correct native | I prefer not to discuss my medicines. |
| Azure from Whisper | I prefer not to discuss my medicines. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I prefer not to discuss my medicines.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>}<br>} |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'en', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_zh_declined

Native reference: 我不想谈论我服用的药物。

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | 我不想谈论我服用的药物 |
| Azure from correct native | I don't want to talk about the medication I take. |
| Azure from Whisper | I don't want to talk about the medication I take |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I don't want to talk about the medication I take",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'zh', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_ms_declined

Native reference: Saya tidak mahu membincangkan ubat-ubatan saya.

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak mahu membincangkan ubat-ubatan saya. |
| Azure from correct native | I don't want to discuss my medications. |
| Azure from Whisper | I don't want to discuss my medications. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I don't want to discuss my medications.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ms', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_ta_declined

Native reference: என் மருந்துகளைப் பற்றி பேச விரும்பவில்லை.

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | என் மருந்துகளைப் பற்றி பேச விரும்பவில்லை. |
| Azure from correct native | I don't want to talk about my medications. |
| Azure from Whisper | I don't want to talk about my medications. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I don't want to talk about my medications.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'ta', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_bn_declined

Native reference: আমি আমার ওষুধ নিয়ে আলোচনা করতে চাই না।

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | আমি আমার অশুদ নিয়ে আলচনা করতে চাইনা। |
| Azure from correct native | I don't want to discuss my medication. |
| Azure from Whisper | I don't want to talk about my evil. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I don't want to talk about my evil.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  },<br>  "uncertainty": {<br>    "explicit": false<br> ,<br>    "evidence": ""<br>  }<br>} |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'bn', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 3e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Whisper corrupts medicine spelling; Azure gives my evil instead of my medication.', 'Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_tl_declined

Native reference: Mas gusto kong huwag pag-usapan ang mga gamot ko.

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | Mas gusto kong huwag pag-usapan ang mga gamot ko. |
| Azure from correct native | I prefer not to talk about my medications. |
| Azure from Whisper | I prefer not to talk about my medications. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I prefer not to talk about my medications.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'tl', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']

### c_id_declined

Native reference: Saya tidak ingin membahas obat-obatan saya.

Expected: I prefer not to discuss my medicines.

| Stage | Actual |
| --- | --- |
| Whisper | Saya tidak ingin membahas obat-obatan saya. |
| Azure from correct native | I don't want to discuss my medications. |
| Azure from Whisper | I don't want to discuss my medications. |
| Extraction | {<br>  "fields": {<br>    "medicine": {<br>      "value": "declined",<br>      "evidence": "I don't want to discuss my medications.",<br>      "assertion": "declined"<br>    },<br>    "dose": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    },<br>    "frequency": {<br>      "value": null,<br>      "evidence": "",<br>      "assertion": "insufficient_detail"<br>    }<br>  }<br>  ,<br>  "uncertainty": {<br>    "explicit": false<br>  ,<br>  "evidence": ""<br>} } |
| Validation | ['medicine: value not supported by evidence', 'medicine: refusal not explicit'] |
| Clarification | {'text': None, 'target_field': None, 'language': 'id', 'review_status': 'development_template_not_independently_reviewed', 'bounded_limit': 1, 'decision': 'manual_review', 'seconds': 2e-06} |
| Summary | Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required. |

Finding: ['Refusal recognized as declined but has unsupported non-null value declined; guard also fails to recognize some refusal paraphrases. Rejection counts as failure.', 'Frozen guard rejects: medicine: value not supported by evidence; medicine: refusal not explicit']
