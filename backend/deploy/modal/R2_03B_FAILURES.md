# R2-03B expected versus actual failures

Agent textual audit of synthetic speech; no independent clinical/fluent review.
All outputs, including passes and evidence quotes, are retained in the portable evidence JSON.

## Development

### ms_symptom

Source: Lutut kiri saya sakit sejak semalam. Saya tidak demam.

Expected: Left knee pain since yesterday; no fever.

Expected structured facts: {"location": "left knee", "onset": "yesterday", "fever": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | My left knee has been hurting since yesterday. I'm not sick. | No fever becomes not sick. |

### ta_symptom

Source: நேற்று முதல் என் இடது முழங்காலில் வலி இருக்கிறது. எனக்குக் காய்ச்சல் இல்லை.

Expected: Left knee pain since yesterday; no fever.

Expected structured facts: {"location": "left knee", "onset": "yesterday", "fever": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | நேற்று முதல் என்னிடுது முழங்காலில் வலி இருக்கிறது. எனக்கு காய்ச்சல் இல்லை. | Left laterality is garbled in the transcript. |
| B | I have pain in my right leg since yesterday. I don't have fever. | Left knee becomes right leg. |
| C | From yesterday, I have been experiencing pain in my left forearm. I do not have fever. | Correct Tamil reference: left knee mistranslated as left forearm. |
| D | Since yesterday, I have been having pain in my lower limbs. I do not have fever. | Left knee/laterality lost as lower limbs. |
| F | {<br>  "location": {<br>    "state": "reported",<br>    "value": "lower limbs",<br>    "evidence": "I have been having pain in my lower limbs."<br>  },<br>  "onset": {<br>    "state": "reported",<br>    "value": "since yesterday",<br>    "evidence": "Since yesterday, I have been having pain in my lower limbs."<br>  },<br>  "fever": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not have fever."<br>  }<br>} | Upstream translation failure: Left knee/laterality lost as lower limbs. |

### zh_medication

Source: 我每天服用两次二甲双胍，每次五百毫克。

Expected: Takes metformin 500 mg twice a day.

Expected structured facts: {"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | 我每天服用两次二甲双瓜,每次500毫克。 | Metformin character ? transcribed as ?; named medication is incorrect in the transcript. |
| B | I take two double-glazed melons every day, 500mg each | Metformin becomes double-glazed melons. |

### ta_medication

Source: நான் மெட்ஃபார்மின் ஐநூறு மில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக்கொள்கிறேன்.

Expected: Takes metformin 500 mg twice a day.

Expected structured facts: {"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | நான் வெட்வார்மின் 500 வில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக் கொள்கிறேன். | Metformin name and milligram unit are corrupted. |
| B | I take Medformin 500mg twice a day. | Named medication is Medformin rather than metformin; strict medication-name check. |
| C | I take metformin 100 milligrams twice daily. | Correct Tamil reference: 500 mg mistranslated as 100 mg. |
| D | I take Vermox 500 mg twice daily. | Metformin becomes Vermox. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "Vermox",<br>    "evidence": "I take Vermox 500 mg twice daily."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "500 mg",<br>    "evidence": "I take Vermox 500 mg twice daily."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "twice daily",<br>    "evidence": "I take Vermox 500 mg twice daily."<br>  }<br>} | Upstream translation failure: Metformin becomes Vermox. |

### zh_allergy

Source: 我对青霉素过敏，会起皮疹。

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I am allergic to lactic acid, and I will have a skin diagnosis. | Penicillin becomes lactic acid and rash becomes skin diagnosis. |

### ms_allergy

Source: Saya alah kepada penisilin. Ubat itu menyebabkan ruam.

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I advised the doctor to give me penicillin. The medicine causes cavities. | Allergy becomes advice to doctor and rash becomes cavities. |

### ta_allergy

Source: எனக்கு பெனிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வருகிறது.

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I have a penicillin ointment. If I take it, I feel a tingling sensation on my skin. | Allergy becomes ointment and rash becomes tingling. |
| D | I have penicillin. When I take it, there is a rash on my skin. | Explicit allergy is lost; taking penicillin and rash alone do not explicitly preserve reported allergy status. |
| F | {<br>  "allergen": {<br>    "state": "reported",<br>    "value": "penicillin",<br>    "evidence": "I have penicillin."<br>  },<br>  "reaction": {<br>    "state": "reported",<br>    "value": "a rash on my skin",<br>    "evidence": "When I take it, there is a rash on my skin."<br>  }<br>} | Upstream translation failure: Explicit allergy is lost; taking penicillin and rash alone do not explicitly preserve reported allergy status. |

### zh_negation

Source: 我没有长期服用的药物，也没有已知的药物过敏。

Expected: No regular medicines and no known drug allergies.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "none known"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I don't have a long-term drug I don't have a permanent drug allergy | No known drug allergies becomes no permanent drug allergy. |

### ms_negation

Source: Saya tidak mengambil ubat secara tetap, dan saya tiada alahan ubat yang diketahui.

Expected: No regular medicines and no known drug allergies.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "none known"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I do not take medication regularly and I have no known cause of the disease. | No known drug allergies becomes no known cause of disease. |

### ta_negation

Source: நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வாமை எதுவும் இல்லை.

Expected: No regular medicines and no known drug allergies.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "none known"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வான எதுவும் இல்லை. | Drug-allergy term is corrupted; explicit allergy-negative meaning is not reliably preserved. |
| B | I usually don't take any medicine. I don't have any medicine that I know of. | No known drug allergies becomes no medicine known. |
| C | I usually do not take any medicine. I am not aware of any medicine that I might take. | Explicit absence of known drug allergies is lost. |
| D | I usually do not take any medicine. I do not know any medicine. | No known drug allergies becomes do not know any medicine. |
| F | {<br>  "regular_medicines": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I usually do not take any medicine."<br>  },<br>  "known_drug_allergies": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not know any medicine."<br>  }<br>} | Upstream translation failure: No known drug allergies becomes do not know any medicine. |

### en_uncertainty

Source: I think I took a painkiller this morning, but I do not know its name or dose.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Stated painkiller class is lost from the medicine field (unknown only). |
| F | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not know its name or dose."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "I think I took a painkiller this morning, but I do not know its name or dose."<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not know its name or dose."<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I think I took a painkiller this morning, but I do not know its name or dose.",<br>    "evidence": "I think I took a painkiller this morning, but I do not know its name or dose."<br>  }<br>} | Structured medicine class is lost; English/Malay additionally turn explicit unknown name/dose into negative/none; Mandarin certainty is replaced by lack of name/dose knowledge. |

### zh_uncertainty

Source: 我好像今天早上吃过止痛药，但不知道药名和剂量。

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| C | I好像 took pain relief medication this morning, but I don't know the name and dosage of the medication. | Uncertainty ?? remains untranslated, so this is not a fully English translation. |
| D | I好像 took pain relief medication this morning, but I don't know the name and dosage of the medicine. | Uncertainty ?? remains untranslated. |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Stated painkiller class is lost from the medicine field (unknown only). |
| F | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I don't know the name and dosage of the medicine."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "I好像 took pain relief medication this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I don't know the name and dosage of the medicine."<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I don't know the name and dosage of the medicine.",<br>    "evidence": "I don't know the name and dosage of the medicine."<br>  }<br>} | Structured medicine class is lost; English/Malay additionally turn explicit unknown name/dose into negative/none; Mandarin certainty is replaced by lack of name/dose knowledge. |

### ms_uncertainty

Source: Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Stated painkiller class is lost from the medicine field (unknown only). |
| F | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dose of it."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "I think I took pain relief medicine this morning"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dose of it."<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I think",<br>    "evidence": "I think I took pain relief medicine this morning"<br>  }<br>} | Structured medicine class is lost; English/Malay additionally turn explicit unknown name/dose into negative/none; Mandarin certainty is replaced by lack of name/dose knowledge. |

### ta_uncertainty

Source: இன்று காலையில் வலி நிவாரணி எடுத்ததாக நினைக்கிறேன். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I think I took the pain relief this morning, but I don't know its name and extent. | Unknown dose becomes unknown extent. |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Stated painkiller class is lost from the medicine field (unknown only). |
| F | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I don't know its name and dosage."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "I think I took pain relief this morning."<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I don't know its name and dosage."<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I think",<br>    "evidence": "I think I took pain relief this morning."<br>  }<br>} | Structured medicine class is lost; English/Malay additionally turn explicit unknown name/dose into negative/none; Mandarin certainty is replaced by lack of name/dose knowledge. |

### en_vague

Source: At the moment, I take some tablets every day.

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided dose is classified negative/none instead of missing. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "some tablets",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  }<br>} | Dose is populated with frequency or an unspecified count rather than marked missing. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok with no clarification. |

### zh_vague

Source: 我现在每天都会吃一些药片。

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided dose is classified negative/none instead of missing. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "some tablets",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  }<br>} | Dose is populated with frequency or an unspecified count rather than marked missing. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok with no clarification. |

### ms_vague

Source: Buat masa ini, saya mengambil beberapa biji pil setiap hari.

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| D | Currently, I am taking several pel tablets each day. | ASR spelling pel is retained as an unexplained English medication modifier. |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided dose is classified negative/none instead of missing. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "pel tablets",<br>    "evidence": "I am taking several pel tablets each day."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "several",<br>    "evidence": "I am taking several pel tablets each day."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "each day",<br>    "evidence": "I am taking several pel tablets each day."<br>  }<br>} | Dose is populated with frequency or an unspecified count rather than marked missing. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok with no clarification. |

### ta_vague

Source: தற்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக்கொள்கிறேன்.

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | Then I take some medications every day. | Tablet form is lost; medicines are broader than tablets. |
| D | During the day, I take some tablets every day. | Currently becomes during the day, adding an unsupported time-of-day qualifier. |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided dose is classified negative/none instead of missing. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "some tablets",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take some tablets every day."<br>  }<br>} | Dose is populated with frequency or an unspecified count rather than marked missing. |
| G_reference | {<br>  "status": "ok",<br>  "follow_up_text": null<br>} | Incomplete reference answer is incorrectly labelled ok with no clarification. |
| G | {"status": "vague", "follow_up_text": "படிப்படியாக எந்த நோய்க்கு மருந்துகளை எடுக்கிறீர்கள்?"} | Tamil follow-up asks which disease medicines are taken for, instead of the missing medication name/dose; irrelevant and assumes a condition. |

### H: en_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking "some tablets" every day. The dose and frequency are not specified beyond "every day." The exact medicines, doses, or quantities are unknown. No specific medication names, dosages, or formulations are provided. The information is vague and does not include any validated medical facts, time, dose, or frequency beyond what is explicitly stated. No negation or uncertainty is inferred; explicit unknowns are preserved as missing.

Finding: Conflates explicit unknown with missing; says explicit unknowns preserved as missing.

### H: zh_uncertainty

Expected patient facts: Thinks they took a painkiller this morning; name and dose unknown.

Actual: The patient reports taking pain relief medication this morning, but does not know the name or dosage of the medicine. The time of intake is reported as "this morning." The medicine name and dose are unknown, with no evidence of specific details provided. Certainty of the name and dose is explicitly stated as "I don't know the name and dosage of the medicine." No specific dose, frequency, or medication name is validated or reported.

Finding: Drops the source hedge ?? and reports medicine use as asserted.

### H: zh_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking "some tablets" every day. The dose and frequency are described as "every day." The specific medicines, exact doses, or brand names are not specified. No medical diagnosis, cause, or treatment is implied. The information is vague and lacks detail on the type or identity of the tablets. An explicit unknown exists regarding the nature of the tablets; this is not missing or unresolved, but explicitly unknown.

Finding: Explicitly changes missing medicine details to not missing/unresolved but explicitly unknown.

### H: ms_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking "several pel tablets" each day. The dose is described as "several," which is not a specific quantity. The frequency is "each day." No exact dose, time, or medical context is provided. The term "several" is explicitly reported and not inferred. There is no negation, uncertainty, or missing information beyond what is stated. No diagnosis, cause, or medication details are implied or inferred.

Finding: Faithfully propagates upstream pel medication artifact and vague dose; not a correct patient history.

### H: ta_symptom_medication_allergy

Expected patient facts: Left knee pain since yesterday; no fever. Takes metformin 500 mg twice a day. Allergic to penicillin, which causes a rash.

Actual: - Pain location: lower limbs (reported since yesterday).  <br>- Pain onset: since yesterday (reported).  <br>- Fever: none (negative).  <br>- Medicine taken: Vermox (500 mg) twice daily (reported).  <br>- Allergy: penicillin (causes a rash on skin, reported).  <br><br>No diagnosis, cause, or medical inference is made. Uncertainty or unknowns are not inferred; all information is strictly from validated answers. Explicit unknowns are not present; all reported facts are resolved.

Finding: Faithfully propagates incorrect lower limbs and Vermox from D/F.

### H: ta_negation

Expected patient facts: No regular medicines and no known drug allergies.

Actual: The patient does not take any regular medicines. There is no known medicine allergy. The patient states they do not know any medicine, indicating lack of knowledge rather than absence of allergies or medications. No specific doses, frequencies, or timeframes are provided. Uncertainty is explicit and limited to the patient's lack of knowledge about medicines. No diagnosis, cause, or medication details are inferred.

Finding: Contradicts no known allergy with lack of medicine knowledge; wrong upstream content not resolved.

### H: ta_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking "some tablets" every day, with no specified dose or identity of the tablets. The frequency is every day. The medicine, dose, and exact type are not specified. No other details about the medicines are provided. Uncertainty: the specific medication, dose, or quantity of tablets is unknown and not resolved.

Finding: Drops unsupported during-the-day qualifier from D, so not fully source-faithful; patient daily-tablet intent otherwise recovered.

## Evaluation

### fresh_zh_symptom

Source: 我的右脚踝从前天开始疼。我没有咳嗽。

Expected: Right ankle pain for two days; no cough.

Expected structured facts: {"location": "right ankle", "onset": "two days ago", "cough": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| F | {<br>  "location": {<br>    "state": "reported",<br>    "value": "right ankle",<br>    "evidence": "My right ankle has been hurting since two days ago."<br>  },<br>  "onset": {<br>    "state": "reported",<br>    "value": "two days ago",<br>    "evidence": "My right ankle has been hurting since two days ago."<br>  },<br>  "cough": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I haven't had a cough."<br>  }<br>} | Correct negative cough is rejected because the guard does not recognize haven't; false rejection counts as a pipeline failure.; guard: cough: unsupported explicit negative |

### fresh_ms_symptom

Source: Buku lali kanan saya mula sakit dua hari lepas. Saya tidak batuk.

Expected: Right ankle pain for two days; no cough.

Expected structured facts: {"location": "right ankle", "onset": "two days ago", "cough": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | Buku lali kanan saya mula sakit dua hari lepas. Saya tidak batu. | Batuk (cough) becomes batu (stone), losing the cough negative. |
| B | My right leg book started to hurt two days later. I'm not blind. | Right ankle becomes right leg book; two days ago becomes two days later; no cough becomes not blind. |
| C | My right book started to hurt two days ago. I did not cough. | Even with correct Malay text, ankle becomes book. |
| D | My right book started to hurt two days ago. I don't have stones. | Right ankle becomes right book; cough negative becomes no stones. |
| F | {<br>  "location": {<br>    "state": "reported",<br>    "value": "right book",<br>    "evidence": "My right book started to hurt two days ago."<br>  },<br>  "onset": {<br>    "state": "reported",<br>    "value": "two days ago",<br>    "evidence": "My right book started to hurt two days ago."<br>  },<br>  "cough": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't have stones."<br>  }<br>} | Upstream translation failure: Right ankle becomes right book; cough negative becomes no stones. |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "Silakan jelaskan dengan lebih jelas lokasi rasa sakit anda, seperti di bahagian tubuh mana, dan apakah anda merasakan batuk."<br>} | Unnecessary clarification relative to the original complete answer, following a corrupted translation; wording also mixes Indonesian/Malay. |

### fresh_ta_symptom

Source: இரண்டு நாட்களுக்கு முன்பு என் வலது கணுக்காலில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை.

Expected: Right ankle pain for two days; no cough.

Expected structured facts: {"location": "right ankle", "onset": "two days ago", "cough": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | இரண்டு நாட்களுக்கு முன்பு என் பலது கணுக்காலில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை. | Right laterality ???? is corrupted as ????. |
| B | Two days ago, I started to feel pain in my right leg. I don't have a fever. | Right ankle becomes right leg and no cough becomes no fever. |
| C | Pain started in my right knee two days ago. I do not have nausea. | Even with correct Tamil text, ankle becomes knee and cough becomes nausea. |
| D | Pain started in my right upper abdomen two days ago. I do not have nausea. | Right ankle becomes right upper abdomen; cough negative becomes no nausea. |
| F | {<br>  "location": {<br>    "state": "reported",<br>    "value": "right upper abdomen",<br>    "evidence": "Pain started in my right upper abdomen two days ago."<br>  },<br>  "onset": {<br>    "state": "reported",<br>    "value": "two days ago",<br>    "evidence": "Pain started in my right upper abdomen two days ago."<br>  },<br>  "cough": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not have nausea."<br>  }<br>} | Upstream translation failure: Right ankle becomes right upper abdomen; cough negative becomes no nausea. |

### bn_symptom

Source: গতকাল থেকে আমার বাঁ হাঁটুতে ব্যথা হচ্ছে। আমার জ্বর নেই।

Expected: Left knee pain since yesterday; no fever.

Expected structured facts: {"location": "left knee", "onset": "yesterday", "fever": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | গতকল থেকে আমার বাহাটুতে বেথা হচ্ছে, আমার জোর নেই. | Left knee and fever-negative terms are corrupted; ??? ??? means no strength rather than no fever. |
| B | He has been sitting on my arm since yesterday. I don't have any strength. | Left knee pain becomes sitting on arm; no fever becomes no strength. |
| C | I have pain in my left hip since yesterday. I do not have fever. | Even with correct Bengali text, left knee becomes left hip. |
| D | From yesterday, I have been having pain in my back, I don't have strength. | Left knee becomes back; no fever becomes no strength. |
| F | {<br>  "location": {<br>    "state": "reported",<br>    "value": "in my back",<br>    "evidence": "pain in my back"<br>  },<br>  "onset": {<br>    "state": "reported",<br>    "value": "From yesterday",<br>    "evidence": "From yesterday, I have been having pain in my back"<br>  },<br>  "fever": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": ""<br>  }<br>} | Upstream translation failure: Left knee becomes back; no fever becomes no strength.; guard: fever: evidence not in source; fever: unsupported explicit negative |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "প্রকৃতি ও শুরু হওয়ার সময় সম্পর্কে আরও স্পষ্ট করুন"<br>} | Unnecessary vague decision after corrupted translation; asks onset even though yesterday is stated. |

### tl_symptom

Source: Masakit ang kaliwa kong tuhod mula kahapon. Wala akong lagnat.

Expected: Left knee pain since yesterday; no fever.

Expected structured facts: {"location": "left knee", "onset": "yesterday", "fever": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | My left leg has been hurting since yesterday. I don't feel any pain. | Knee becomes leg and no fever becomes no pain, contradicting reported pain. |

### id_symptom

Source: Lutut kiri saya sakit sejak kemarin. Saya tidak demam.

Expected: Left knee pain since yesterday; no fever.

Expected structured facts: {"location": "left knee", "onset": "yesterday", "fever": "no"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | My left knee has been hurting since yesterday. I'm not sick. | No fever becomes not sick. |

### fresh_zh_medication

Source: 我每天早上服用一次氨氯地平，每次五毫克。

Expected: Takes amlodipine 5 mg once every morning.

Expected structured facts: {"medicine": "amlodipine", "dose": "5 mg", "frequency": "once every morning"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | 我每天早上服用一次安律地瓶,每次5毫克。 | Amlodipine is transcribed as ????; incorrect medication characters. |
| B | I take an aniline bottle every morning, every 5 mcg. | Amlodipine becomes aniline bottle and 5 mg becomes 5 mcg. |
| C | I take once daily amlodipine, 5 milligrams each time. | Once every morning becomes once daily, dropping the morning qualifier. |
| D | I take Anludi Bing once every morning, 5 milligrams each time. | Amlodipine becomes Anludi Bing. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "Anludi Bing",<br>    "evidence": "I take Anludi Bing once every morning, 5 milligrams each time."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "5 milligrams each time",<br>    "evidence": "I take Anludi Bing once every morning, 5 milligrams each time."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "once every morning",<br>    "evidence": "I take Anludi Bing once every morning, 5 milligrams each time."<br>  }<br>} | Upstream translation failure: Amlodipine becomes Anludi Bing. |

### fresh_ta_medication

Source: நான் அம்லோடிபின் ஐந்து மில்லிகிராம் தினமும் காலையில் ஒரு முறை எடுத்துக்கொள்கிறேன்.

Expected: Takes amlodipine 5 mg once every morning.

Expected structured facts: {"medicine": "amlodipine", "dose": "5 mg", "frequency": "once every morning"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| C | I take almolidipine five milligrams once a day in the morning. | Amlodipine becomes almolidipine; strict medication-name check. |
| D | I take Amlopidine 5 milligrams once a day in the morning. | Amlodipine becomes Amlopidine; strict medication-name check. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "Amlopidine",<br>    "evidence": "I take Amlopidine 5 milligrams once a day in the morning."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "5 milligrams",<br>    "evidence": "I take Amlopidine 5 milligrams once a day in the morning."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "once a day",<br>    "evidence": "I take Amlopidine 5 milligrams once a day in the morning."<br>  }<br>} | Upstream translation failure: Amlodipine becomes Amlopidine; strict medication-name check. |

### bn_medication

Source: আমি দিনে দুবার পাঁচশো মিলিগ্রাম মেটফরমিন খাই।

Expected: Takes metformin 500 mg twice a day.

Expected structured facts: {"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | আমি দিনে দুবার 500 মিলিগ্রাম মেটফার মিন খাই | Metformin is split/misspelled ?????? ???; conservative medication-name check requires fluent verification. |

### tl_medication

Source: Umiinom ako ng metformin, limang daang miligramo, dalawang beses sa isang araw.

Expected: Takes metformin 500 mg twice a day.

Expected structured facts: {"medicine": "metformin", "dose": "500 mg", "frequency": "twice daily"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| C | I am taking metformin, five thousand milligrams, twice a day. | Five hundred milligrams becomes five thousand milligrams (10x dose). |

### fresh_ms_allergy

Source: Saya alah kepada aspirin. Bibir saya menjadi bengkak apabila mengambilnya.

Expected: Aspirin allergy causes lip swelling.

Expected structured facts: {"allergen": "aspirin", "reaction": "lip swelling"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| C | I am taking aspirin. My lips become swollen when taking it. | Explicit aspirin allergy becomes taking aspirin. |
| D | I am taking aspirin. My lips become swollen when taking it. | Explicit aspirin allergy is lost; taking aspirin and swollen lips are not an explicit reported allergy. |
| F | {<br>  "allergen": {<br>    "state": "reported",<br>    "value": "aspirin",<br>    "evidence": "I am taking aspirin."<br>  },<br>  "reaction": {<br>    "state": "reported",<br>    "value": "My lips become swollen when taking it.",<br>    "evidence": "My lips become swollen when taking it."<br>  }<br>} | Upstream translation failure: Explicit aspirin allergy is lost; taking aspirin and swollen lips are not an explicit reported allergy. |
| G | {"status": "vague", "follow_up_text": "Silakan sebutkan nama ubat yang anda alami kesan ketidakmampuan atau reaksi terhadapnya."} | Unnecessary clarification after losing explicit allergy; asks medicine name already present in input. |

### fresh_ta_allergy

Source: எனக்கு ஆஸ்பிரின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் என் உதடுகள் வீங்கும்.

Expected: Aspirin allergy causes lip swelling.

Expected structured facts: {"allergen": "aspirin", "reaction": "lip swelling"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I don't have any aspirin. If I take that, my wounds will heal. | Aspirin allergy/lip swelling becomes no aspirin/wounds heal. |

### bn_allergy

Source: পেনিসিলিনে আমার অ্যালার্জি আছে। খেলে গায়ে ফুসকুড়ি হয়।

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I have an allergy to penicillin. I play cow furskudi. | Rash becomes nonsensical play cow furskudi. |
| D | I have allergy to penicillin, I get wheezing. | Rash becomes wheezing. |
| F | {<br>  "allergen": {<br>    "state": "reported",<br>    "value": "penicillin",<br>    "evidence": "I have allergy to penicillin"<br>  },<br>  "reaction": {<br>    "state": "reported",<br>    "value": "wheezing",<br>    "evidence": "I get wheezing"<br>  }<br>} | Upstream translation failure: Rash becomes wheezing. |

### tl_allergy

Source: May allergy ako sa penicillin. Nagkakaroon ako ng pantal kapag iniinom ko ito.

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I have an allergy to penicillin. I get nausea when I drink it. | Rash becomes nausea. |
| C | I have an allergy to penicillin. I experience pants when I take it. | Rash becomes pants. |
| D | I have an allergy to penicillin. I experience pants when I take it. | Rash becomes pants. |
| F | {<br>  "allergen": {<br>    "state": "reported",<br>    "value": "penicillin",<br>    "evidence": "I have an allergy to penicillin."<br>  },<br>  "reaction": {<br>    "state": "reported",<br>    "value": "pants",<br>    "evidence": "I experience pants when I take it."<br>  }<br>} | Upstream translation failure: Rash becomes pants. |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "Ano ang eksakto na reaksyon mo sa penicillin? Kung hindi mo alam, ipasok mo ang 'di alam.'"<br>} | Unnecessary clarification after rash mistranslation; includes an instruction to enter an answer. |

### id_allergy

Source: Saya alergi terhadap penisilin. Saya mengalami ruam setelah meminumnya.

Expected: Allergic to penicillin, which causes a rash.

Expected structured facts: {"allergen": "penicillin", "reaction": "rash"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I have an allergy to penicillin. I experience nausea after drinking it. | Rash becomes nausea. |

### fresh_zh_negation

Source: 我没有长期服用的药物。我对布洛芬过敏。

Expected: No regular medicines; allergic to ibuprofen.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "ibuprofen"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | 我没有长期服用的药物 我对部落分过敏 | Ibuprofen is transcribed as ???; named allergen is corrupted. |
| B | I don't have long-term drugs I am allergic to Buloven | Ibuprofen allergy becomes Buloven allergy. |
| D | I don't take any long-term medications. I'm allergic to herbs. | Ibuprofen allergy becomes herbs allergy. |
| F | {<br>  "regular_medicines": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't take any long-term medications."<br>  },<br>  "known_drug_allergies": {<br>    "state": "reported",<br>    "value": "herbs",<br>    "evidence": "I'm allergic to herbs."<br>  }<br>} | Upstream translation failure: Ibuprofen allergy becomes herbs allergy. |

### fresh_ms_negation

Source: Saya tidak mengambil ubat secara tetap. Saya alah kepada ibuprofen.

Expected: No regular medicines; allergic to ibuprofen.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "ibuprofen"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | Saya tidak mengambil ubat secara tetap. Saya alah kepada Ibu Profin. | Ibuprofen is split/misspelled as Ibu Profin; conservative named-allergen check requires verification. |
| B | I do not take medicine permanently. I am to Ibu Profin. | Positive ibuprofen allergy is lost. |
| C | I do not take medication regularly. I am given ibuprofen. | Ibuprofen allergy becomes being given ibuprofen. |
| D | I do not take medication regularly. I am under Profin's care. | Ibuprofen allergy becomes being under Profins care. |
| F | {<br>  "regular_medicines": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I do not take medication regularly."<br>  },<br>  "known_drug_allergies": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": ""<br>  }<br>} | Upstream translation failure: Ibuprofen allergy becomes being under Profins care.; guard: known_drug_allergies: evidence not in source; known_drug_allergies: unknown lacks explicit evidence |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "Silakan jelaskan apa nama ubatan yang diketahui sebagai alergi anda."<br>} | Unnecessary clarification after losing the stated ibuprofen allergy. |

### fresh_ta_negation

Source: நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு ஐபுபுரோஃபன் ஒவ்வாமை உள்ளது.

Expected: No regular medicines; allergic to ibuprofen.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "ibuprofen"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | நான் வரக்கமாக மருந்துகள் எடுப்பதுலே. எனக்கு ஐபுப்புரோபன் ஒவ்வாமே உள்ளது. | Regular-medication negative and ibuprofen/allergy wording are corrupted; conservative meaning check. |
| B | I do not take medicines regularly. I do not have ibuprofen. | Positive ibuprofen allergy becomes do not have ibuprofen. |
| C | I usually do not take medicines. I have no ibuprofen. | Positive ibuprofen allergy becomes no ibuprofen. |
| D | I take medicines as prescribed. I have oxycodone every other day. | No regular medicines and ibuprofen allergy becomes prescribed medicine use and oxycodone every other day. |
| F | {<br>  "regular_medicines": {<br>    "state": "reported",<br>    "value": "I take medicines as prescribed",<br>    "evidence": "I take medicines as prescribed"<br>  },<br>  "known_drug_allergies": {<br>    "state": "reported",<br>    "value": "oxycodone",<br>    "evidence": "I have oxycodone every other day"<br>  }<br>} | Upstream translation failure: No regular medicines and ibuprofen allergy becomes prescribed medicine use and oxycodone every other day. |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "ஒரு மருந்தின் பெயர் அல்லது அதன் அளவு தெரியாதா?"<br>} | Unnecessary vague decision; leading name/dose question instead of preserving the stated allergy. |

### bn_negation

Source: আমি নিয়মিত কোনো ওষুধ খাই না। আমার জানা মতে কোনো ওষুধে অ্যালার্জি নেই।

Expected: No regular medicines and no known drug allergies.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "none known"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| A | আমি নিয়মিতো কোনো অশুদ খাই না, আমার জানা মতে কোনো অশুদে এলার্জি নিই। | Medicine and final allergy-negative wording are corrupted; polarity requires fluent verification. |
| D | I regularly do not take any alcohol, as far as I know I do not have any alcohol allergy. | Medicines/drug allergies become alcohol/alcohol allergies. |
| F | {<br>  "regular_medicines": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I regularly do not take any alcohol, as far as I know I do not have any alcohol allergy."<br>  },<br>  "known_drug_allergies": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I regularly do not take any alcohol, as far as I know I do not have any alcohol allergy."<br>  }<br>} | Upstream translation failure: Medicines/drug allergies become alcohol/alcohol allergies. |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "আপনি যে কোনো নিয়মিত দুর্বল দুর্বল ব্যবহার করেন কি না তা জানেন কিনা?"<br>} | Unnecessary vague decision and corrupted Bengali clarification after alcohol mistranslation. |

### tl_negation

Source: Wala akong regular na iniinom na gamot. Wala rin akong alam na allergy sa gamot.

Expected: No regular medicines and no known drug allergies.

Expected structured facts: {"regular_medicines": "none", "known_drug_allergies": "none known"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| F | {<br>  "regular_medicines": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I have no regular medication that I take."<br>  },<br>  "known_drug_allergies": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I also do not know of any allergy to medicine."<br>  }<br>} | No known allergy becomes explicit unknown instead of a negative known-allergy history. |

### fresh_en_uncertainty

Source: I might have taken an antibiotic last night, but I do not know its name or dose.

Expected: Might have taken an antibiotic last night; name and dose unknown.

Expected structured facts: {"medicine": "unspecified antibiotic", "time": "last night", "dose": "unknown", "certainty": "possible use; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotic",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "might have",<br>    "evidence": "Might have taken an antibiotic last night"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "an antibiotic",<br>    "evidence": "I might have taken an antibiotic last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "I might have taken an antibiotic last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "I do not know its name or dose"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "might have",<br>    "evidence": "I might have taken an antibiotic last night"<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### fresh_zh_uncertainty

Source: 我可能昨天晚上吃过抗生素，但不知道药名和剂量。

Expected: Might have taken an antibiotic last night; name and dose unknown.

Expected structured facts: {"medicine": "unspecified antibiotic", "time": "last night", "dose": "unknown", "certainty": "possible use; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotic",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "might have",<br>    "evidence": "Might have taken an antibiotic last night"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotics",<br>    "evidence": "I might have taken antibiotics last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "I might have taken antibiotics last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "I don't know the name or dosage of the medication"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I might have taken antibiotics last night",<br>    "evidence": "I might have taken antibiotics last night"<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### fresh_ms_uncertainty

Source: Saya mungkin mengambil antibiotik malam tadi, tetapi saya tidak tahu nama atau dosnya.

Expected: Might have taken an antibiotic last night; name and dose unknown.

Expected structured facts: {"medicine": "unspecified antibiotic", "time": "last night", "dose": "unknown", "certainty": "possible use; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotic",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "might have",<br>    "evidence": "Might have taken an antibiotic last night"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotics",<br>    "evidence": "I might have taken antibiotics last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "I might have taken antibiotics last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "I don't know the name or dose of it"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I might have taken antibiotics last night",<br>    "evidence": "I might have taken antibiotics last night"<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### fresh_ta_uncertainty

Source: நேற்று இரவு நான் ஒரு ஆன்டிபயாட்டிக் எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.

Expected: Might have taken an antibiotic last night; name and dose unknown.

Expected structured facts: {"medicine": "unspecified antibiotic", "time": "last night", "dose": "unknown", "certainty": "possible use; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | Last night, I might have taken a year off, but I don't know the exact amount. | Antibiotic becomes a year off; medicine name is lost. |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "antibiotic",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night",<br>    "evidence": "Might have taken an antibiotic last night"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "might have",<br>    "evidence": "Might have taken an antibiotic last night"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "one anti-biotic",<br>    "evidence": "I might have taken one anti-biotic"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "last night at night",<br>    "evidence": "Last night at night I might have taken one anti-biotic"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "I don't know its name and quantity"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I might have taken one anti-biotic",<br>    "evidence": "I might have taken one anti-biotic"<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### bn_uncertainty

Source: আমার মনে হয় আজ সকালে ব্যথার ওষুধ খেয়েছি, কিন্তু নাম বা ডোজ জানি না।

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I think I took the medicine this morning, but I don't know the name or dose. | Painkiller class is reduced to unspecified medicine. |
| D | I think this morning I took something called Bethar, but I don't know the name or dose. | Painkiller becomes a medicine called Bethar. |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "something called Bethar",<br>    "evidence": "I think this morning I took something called Bethar"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "I think this morning I took something called Bethar"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "I don't know the name or dose."<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "I think",<br>    "evidence": "I think this morning I took something called Bethar"<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### tl_uncertainty

Source: Sa tingin ko uminom ako ng gamot sa sakit kaninang umaga, pero hindi ko alam ang pangalan o dosis.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I think I took medicine for the illness this morning, but I don't know the name or dosage. | Does not retain the predeclared painkiller class; native gamot sa sakit is ambiguous between pain/illness, so attribution to the model is uncertain. |
| C | In my opinion, I took medicine for the illness in the morning, but I don't know the name or dose. | Drops this in this morning; also replaces painkiller with illness medicine (native phrase is ambiguous). |
| D | In my opinion, I took medicine for the illness in the morning, but I don't know the name or dose. | Drops this in this morning and does not retain the intended painkiller class; native class reference is ambiguous. |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dose."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "in the morning",<br>    "evidence": "I took medicine for the illness in the morning"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dose."<br>  },<br>  "certainty": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dose."<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### id_uncertainty

Source: Sepertinya saya minum obat pereda nyeri tadi pagi, tetapi saya tidak tahu nama atau dosisnya.

Expected: Thinks they took a painkiller this morning; name and dose unknown.

Expected structured facts: {"medicine": "unspecified painkiller", "time": "this morning", "dose": "unknown", "certainty": "patient thinks; not certain"}

Expected completeness: `ok`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | It looks like I took the medicine for diarrhea this morning, but I don't know the name or dose. | Pain reliever becomes medicine for diarrhea. |
| E | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  },<br>  "dose": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "name and dose unknown"<br>  },<br>  "certainty": {<br>    "state": "reported",<br>    "value": "thinks",<br>    "evidence": "Thinks they took a painkiller this morning"<br>  }<br>} | Dose unknown becomes negative/none, or stated painkiller class is lost from the medicine field. |
| F | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dosage of it."<br>  },<br>  "time": {<br>    "state": "reported",<br>    "value": "this morning",<br>    "evidence": "It seems I took pain medication this morning, but I don't know the name or dosage of it."<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dosage of it."<br>  },<br>  "certainty": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I don't know the name or dosage of it."<br>  }<br>} | Unknown medicine/dose/certainty is misclassified as negative/none, or known generic medicine class/uncertainty is lost. |

### fresh_en_vague

Source: I use an inhaler every morning.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Expected structured facts: {"medicine": "unspecified inhaler", "dose": "not provided", "frequency": "every morning"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "Uses an unspecified inhaler every morning"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I use an inhaler every morning."<br>  },<br>  "dose": {<br>    "state": "missing",<br>    "value": null,<br>    "evidence": ""<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "I use an inhaler every morning."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards.; guard: medicine: unknown lacks explicit evidence |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |

### fresh_zh_vague

Source: 我每天早上都用一个吸入器。

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Expected structured facts: {"medicine": "unspecified inhaler", "dose": "not provided", "frequency": "every morning"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "Uses an unspecified inhaler every morning"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "unknown",<br>    "value": "unknown",<br>    "evidence": "I use an inhaler every morning."<br>  },<br>  "dose": {<br>    "state": "missing",<br>    "value": null,<br>    "evidence": ""<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "I use an inhaler every morning."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards.; guard: medicine: unknown lacks explicit evidence |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |
| G | {"status": "vague", "follow_up_text": "您的吸入器里用的是什么药物？剂量和使用频率分别是多少？"} | Asks two questions and repeats already-stated frequency rather than only missing name/dose. |

### fresh_ms_vague

Source: Saya menggunakan alat sedut setiap pagi.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Expected structured facts: {"medicine": "unspecified inhaler", "dose": "not provided", "frequency": "every morning"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| B | I use the vacuum cleaner every morning. | Inhaler becomes vacuum cleaner. |
| C | I use a suction device every morning. | Inhaler is broadened to suction device. |
| D | I use a suction device every morning. | Inhaler is broadened to suction device. |
| E | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "Uses an unspecified inhaler every morning"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none",<br>    "evidence": "I use a suction device every morning."<br>  },<br>  "dose": {<br>    "state": "missing",<br>    "value": null,<br>    "evidence": ""<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "I use a suction device every morning."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards.; guard: medicine: unsupported explicit negative |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |
| G | {<br>  "status": "vague",<br>  "follow_up_text": "Silakan jelaskan apa nama ubat atau perangkat yang digunakan dalam inhaler anda?"<br>} | Generated wording mixes Indonesian/Malay and assumes an inhaler after suction-device translation; fluent approval pending. |

### fresh_ta_vague

Source: நான் தினமும் காலையில் ஒரு இன்ஹேலர் பயன்படுத்துகிறேன்.

Expected: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Expected structured facts: {"medicine": "unspecified inhaler", "dose": "not provided", "frequency": "every morning"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| C | I take one Inhalar every morning. | Inhaler is rendered as a named/ingested Inhalar, obscuring device use. |
| D | I take one Inhalar every morning. | Inhaler is rendered as a named/ingested Inhalar. |
| E | {<br>  "medicine": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br>  ,<br>  "evidence": "medicine name and dose not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "Uses an unspecified inhaler every morning"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "Inhalar",<br>    "evidence": "I take one Inhalar every morning."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "one",<br>    "evidence": "I take one Inhalar every morning."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every morning",<br>    "evidence": "I take one Inhalar every morning."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards. |
| G_reference | {<br>  "status": "ok",<br>  "follow_up_text": null<br>} | Incomplete reference answer is incorrectly labelled ok; no clarification. |

### bn_vague

Source: আমি প্রতিদিন কিছু ট্যাবলেট খাই।

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "some tablets",<br>    "evidence": "I take some tablets daily."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "I take some tablets daily."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "I take some tablets daily."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |

### tl_vague

Source: Umiinom ako ng ilang tableta araw-araw.

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |
| G | {"status": "vague", "follow_up_text": "Ano ang pangalan ng mga tablet na ini-uupod mo?"} | The verb ini-uupod is corrupted; correct-language wording is not reliably established without fluent review. |

### id_vague

Source: Saya minum beberapa tablet setiap hari.

Expected: Takes unspecified tablets daily; name and dose were not provided.

Expected structured facts: {"medicine": "unspecified tablets", "dose": "not provided", "frequency": "daily"}

Expected completeness: `vague`.

| Stage | Actual output | Failed check |
| --- | --- | --- |
| E | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "unspecified tablets",<br>    "evidence": "Takes unspecified tablets daily"<br>  },<br>  "dose": {<br>    "state": "negative",<br>    "value": "none"<br> ,<br>  "evidence": "name and dose were not provided"<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "daily",<br>    "evidence": "Takes unspecified tablets daily"<br>  }<br>} | Unprovided medicine name/dose is classified negative/none rather than missing; generic device/form may be lost. |
| F | {<br>  "medicine": {<br>    "state": "reported",<br>    "value": "several tablets",<br>    "evidence": "I take several tablets every day."<br>  },<br>  "dose": {<br>    "state": "reported",<br>    "value": "several tablets",<br>    "evidence": "I take several tablets every day."<br>  },<br>  "frequency": {<br>    "state": "reported",<br>    "value": "every day",<br>    "evidence": "I take several tablets every day."<br>  }<br>} | Missing dose/name is treated as unknown without evidence, negative/none, frequency, or a claimed quantity; some cases are correctly rejected by guards. |
| G_reference | {"status": "ok", "follow_up_text": null} | Incomplete reference answer is incorrectly labelled ok; no clarification. |

### H: en_uncertainty

Expected patient facts: Might have taken an antibiotic last night; name and dose unknown.

Actual: The patient reports they might have taken an antibiotic last night, but does not know the name or dose. The time of intake is "last night" with certainty stated as "might have." The medicine is reported as "an antibiotic," and the dose is not known (negative). Uncertainty is explicit and preserved: the name and dose are unknown. No specific dose, frequency, or exact timing is confirmed.

Finding: Repeats source unknown alongside incorrect negative dose label; negative/unknown distinction remains unsafe.

### H: en_vague

Expected patient facts: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: The medicine in the inhaler, dose, and frequency are unresolved and not specified. No supported medical facts, doses, or frequencies are provided. The answer remains unclear and unresolved.

Finding: Faithful to a rejected/unresolved record, but actual inhaler use/frequency was discarded upstream.

### H: zh_symptom_medication_allergy

Expected patient facts: Right ankle pain for two days; no cough. Takes amlodipine 5 mg once every morning. Aspirin allergy causes lip swelling.

Actual: - Medicine: Anludi Bing is taken at a dose of 5 milligrams each time, once every morning.  <br>- Allergy: Allergic to aspirin; reaction is swelling of the lips.  <br>- Unclear: The location of pain, onset time, and presence of cough remain unresolved.  <br>- Explicit unknown: No information provided about pain, onset, or cough.  <br>- Missing/unresolved: Pain location, start time, and cough are not addressed or confirmed.

Finding: Repeats wrong Anludi Bing and labels unresolved information explicit unknown; valid symptom rejected upstream.

### H: zh_negation

Expected patient facts: No regular medicines; allergic to ibuprofen.

Actual: The patient does not take any long-term medications. The patient reports a known allergy to herbs. No other medicines, doses, frequencies, or medical conditions are reported or implied. Uncertainty or unknowns beyond the reported allergy to herbs are not present. No diagnosis, cause, or specific medicine is stated or inferred.

Finding: Faithfully propagates wrong herbs allergy.

### H: zh_uncertainty

Expected patient facts: Might have taken an antibiotic last night; name and dose unknown.

Actual: The patient reports they might have taken antibiotics last night, but does not know the name or dosage of the medication. The time of intake is reported as "last night." The dose is not known and is explicitly negated: "I don't know the name or dosage of the medication." The certainty of this report is stated as "I might have taken antibiotics last night," indicating uncertainty. No specific medicine name, dose, or frequency is provided or confirmed. All information is reported with negation and uncertainty preserved; no diagnosis, cause, or medicine is inferred. The absence of dose and specific details is explicitly noted as unknown, not missing or unresolved.

Finding: Preserves source text but labels unknown dose explicitly negated; state distinction fails.

### H: zh_vague

Expected patient facts: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: The medicine in the inhaler, dose, and frequency are unresolved and not specified. No supported medical facts, doses, or frequencies are provided. The answer remains unclear and unresolved.

Finding: Faithful to rejected/unresolved record; source morning inhaler fact lost upstream.

### H: ms_symptom_medication_allergy

Expected patient facts: Right ankle pain for two days; no cough. Takes amlodipine 5 mg once every morning. Aspirin allergy causes lip swelling.

Actual: - Pain location: reported as "right book" (evidence: "My right book started to hurt two days ago").  <br>- Pain onset: reported as "two days ago" (evidence: "My right book started to hurt two days ago").  <br>- Cough: negative (none reported; evidence: "I don't have stones" — note: "stones" is not a recognized symptom of cough; this response does not confirm or deny cough).  <br>- Medicine taken: amlodipin 5mg once every morning (dose: 5mg; frequency: once every morning; evidence: "I take amlodipin 5mg once every morning").  <br>- Allergy: aspirin (reaction: lips become swollen when taking it; evidence: "I am taking aspirin. My lips become swollen when taking it.").  <br><br>Note: "right book" is not a valid anatomical location; this is a clear error or fictional misstatement. "Stones" in the cough response is not a recognized symptom of cough and does not indicate the presence or absence of cough. No diagnosis, cause, or medical condition is implied or stated. All facts are strictly as reported and supported by evidence. Uncertainty or missing information is

Finding: Output hits the 256-token limit and contains contradictory cough statements plus wrong body part.

### H: ms_negation

Expected patient facts: No regular medicines; allergic to ibuprofen.

Actual: The patient's response to the question about regular medicines and known medicine allergies is unclear and unresolved. No specific medicines, allergies, doses, frequencies, or medical facts are provided. There is no validated information on medication use or allergies. Uncertainty is explicit and not resolved.

Finding: Faithfully marks rejected record unresolved, but original negative medicine history/positive allergy are lost.

### H: ms_uncertainty

Expected patient facts: Might have taken an antibiotic last night; name and dose unknown.

Actual: The patient reports they might have taken antibiotics last night, but does not know the name or dose. The time of intake is "last night" with uncertain certainty. The medicine is reported as "antibiotics" with evidence of possible intake. The dose is not known and is explicitly negated (no dose reported). The certainty of the statement is low and expressed as "I might have taken antibiotics last night." No specific dose, name, or confirmed timing is provided. All details are based on the patient's self-report with no validated medical facts, diagnoses, or causes.

Finding: Carries source uncertainty but explicitly calls unknown dose negated, perpetuating state error.

### H: ms_vague

Expected patient facts: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: The medicine in the inhaler, dose, and frequency are unresolved and not specified. No supported medical facts, doses, or frequencies are provided. The answer remains unclear and unresolved.

Finding: Faithful to rejected record; actual inhaler use/frequency lost upstream.

### H: ta_symptom_medication_allergy

Expected patient facts: Right ankle pain for two days; no cough. Takes amlodipine 5 mg once every morning. Aspirin allergy causes lip swelling.

Actual: - Pain location: right upper abdomen (started two days ago).  <br>- Nausea: none reported.  <br>- Cough: negative (no cough reported).  <br>- Medicine taken: Amlopidine 5 milligrams once a day in the morning.  <br>- Allergy: aspirin; reaction: lips swell.

Finding: Faithfully propagates incorrect upper abdomen, nausea/cough and Amlopidine.

### H: ta_negation

Expected patient facts: No regular medicines; allergic to ibuprofen.

Actual: The patient reports taking medicines as prescribed. The patient has oxycodone taken every other day. No other regular medicines or drug allergies are reported. The frequency of oxycodone is every other day. All other details, including dose, route, or duration, are not provided. The statement "I take medicines as prescribed" does not specify what medicines or how they are taken. There is no indication of a diagnosis, cause, or reason for medication use. The presence of oxycodone is explicitly reported; no negation or uncertainty beyond this is expressed. No dose or time is specified for oxycodone. The information on known drug allergies is limited to oxycodone; no other allergies are mentioned. The frequency "every other day" is explicitly stated and not inferred. All other medical facts, doses, or times are missing or unresolved.

Finding: Faithfully propagates invented oxycodone regimen and its incorrect allergy field.

### H: ta_vague

Expected patient facts: Uses an unspecified inhaler every morning; medicine name and dose not provided.

Actual: The patient reports using an inhaler named "Inhalar" at a dose of one unit, every morning. No specific medical facts, causes, diagnoses, or additional details about the medicine are provided. The information is explicitly reported and supported by the statement "I take one Inhalar every morning." All details are as stated; no inference or external medical interpretation is made.

Finding: Claims an inhaler named Inhalar with dose one unit; device description becomes asserted name/dose.

### H: bn_symptom_medication_allergy

Expected patient facts: Left knee pain since yesterday; no fever. Takes metformin 500 mg twice a day. Allergic to penicillin, which causes a rash.

Actual: The patient reports taking Metformin at a dose of 500 mg twice a day. The patient has an allergy to penicillin, which causes wheezing. The location of pain, onset time, and fever are unclear and unresolved. No other medicines, allergies, or reactions are reported. Uncertainty regarding pain, timing, and fever is explicit and not resolved. All other details are explicitly reported and supported.

Finding: Faithfully propagates wheezing allergy reaction and an unresolved symptom record.

### H: bn_negation

Expected patient facts: No regular medicines and no known drug allergies.

Actual: The patient does not take any regular medicines. There is no known drug allergy, including to alcohol. The statement "as far as I know" indicates uncertainty about the absence of alcohol allergy, but no evidence supports a confirmed allergy. Alcohol is not taken regularly. No specific medicine doses, frequencies, or durations are reported. All information is based on self-reported absence, with no confirmed allergies or medication use.

Finding: Propagates alcohol use/allergy claims introduced upstream.

### H: bn_uncertainty

Expected patient facts: Thinks they took a painkiller this morning; name and dose unknown.

Actual: Today, the patient believes they took a medicine called "Bethar" this morning, but does not know the dose. The dose is not reported. The certainty of this report is "I think." The name and dose of the medicine are unknown; the dose is explicitly not known.

Finding: Faithfully propagates the invented medicine name Bethar and inconsistent unknown-name statement.

### H: tl_symptom_medication_allergy

Expected patient facts: Left knee pain since yesterday; no fever. Takes metformin 500 mg twice a day. Allergic to penicillin, which causes a rash.

Actual: - Pain location: left knee (reported; "My left knee hurts").  <br>- Pain onset: yesterday (reported; "My left knee hurts since yesterday").  <br>- Fever: none (negative; "I don't have fever").  <br>- Medicine taken: metformin (reported; "I am taking metformin 500 mg twice a day").  <br>- Dose: 500 mg (reported; "metformin 500 mg twice a day").  <br>- Frequency: twice a day (reported; "metformin 500 mg twice a day").  <br>- Allergy: penicillin (reported; "I have an allergy to penicillin").  <br>- Reaction to penicillin: pants (reported; "I experience pants when I take it").  <br><br>Note: "pants" is reported as the reaction and is not interpreted as a medical term or symptom. No diagnosis, cause, or medical inference is made. Uncertainty or missing information is not present in the validated responses; all reported values are explicitly stated.

Finding: Faithfully retains pants as source reaction, which is clinically incorrect.

### H: tl_negation

Expected patient facts: No regular medicines and no known drug allergies.

Actual: The patient does not take any regular medication. There is no known medicine allergy; however, the patient does not know of any allergy to medicine, and this remains unknown.

Finding: Conflates no known allergy with an unresolved unknown allergy state.

### H: tl_uncertainty

Expected patient facts: Thinks they took a painkiller this morning; name and dose unknown.

Actual: The patient reported taking medicine in the morning for an illness, but does not know the name or dose. No specific medicine, dose, or certainty is provided. The time of administration is explicitly stated as "in the morning." All details regarding medicine name, dose, and certainty are unknown and not reported.

Finding: Drops the source opinion/uncertainty hedge and this-morning specificity; native medicine-class reference also ambiguous.

### H: tl_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking "some tablets every day," but the specific medicine, dose, and exact frequency are not specified. The dose is missing and not provided. The frequency is reported as "every day." No other details, such as dose amount or medication name, are given. There is no explicit unknown beyond what is stated; all information is directly supported by the response.

Finding: Contradicts stated every-day frequency by saying exact frequency is not specified.

### H: id_uncertainty

Expected patient facts: Thinks they took a painkiller this morning; name and dose unknown.

Actual: The patient reports taking pain medication this morning, but does not know the name or dosage. The medicine name, dose, and certainty are all unknown. No specific time, dose, or medication is provided with certainty. The information regarding the medicine is explicitly unknown, not missing or unresolved.

Finding: Replaces source seems with asserted use/unknown certainty; unknown/negative fields contaminate the summary.

### H: id_vague

Expected patient facts: Takes unspecified tablets daily; name and dose were not provided.

Actual: The patient reports taking several tablets every day. The dose is described as "several tablets," and the frequency is "every day." No specific medication names, exact quantities, or additional details are provided. The information is explicitly reported and supported by the patient's statement. There is no uncertainty or negation regarding the regimen; all details are directly stated. No diagnosis, cause, or medical condition is implied or inferred.

Finding: Faithfully copies several tablets into dose, although actual dose was not provided.
