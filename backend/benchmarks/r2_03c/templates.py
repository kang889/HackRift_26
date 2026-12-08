"""Development-only multilingual prompts and deterministic source-traceable summaries."""

# ruff: noqa: E501
# These literals require independent fluent/clinical review before product use.
import time

TEMPLATES = {
    "medicine": {
        "en": "What is the name of the medicine you use?",
        "zh": "您使用的药叫什么名字？",
        "ms": "Apakah nama ubat yang anda gunakan?",
        "ta": "நீங்கள் பயன்படுத்தும் மருந்தின் பெயர் என்ன?",
        "bn": "আপনি যে ওষুধটি ব্যবহার করেন তার নাম কী?",
        "tl": "Ano ang pangalan ng gamot na ginagamit mo?",
        "id": "Apa nama obat yang Anda gunakan?",
    },
    "dose": {
        "en": "What dose of that medicine do you use?",
        "zh": "您使用这种药的剂量是多少？",
        "ms": "Berapakah dos ubat itu yang anda gunakan?",
        "ta": "அந்த மருந்தை நீங்கள் எந்த அளவில் பயன்படுத்துகிறீர்கள்?",
        "bn": "আপনি ওই ওষুধটি কত ডোজে ব্যবহার করেন?",
        "tl": "Ano ang dosis ng gamot na ginagamit mo?",
        "id": "Berapa dosis obat itu yang Anda gunakan?",
    },
    "frequency": {
        "en": "How often do you use that medicine?",
        "zh": "您多久使用一次这种药？",
        "ms": "Berapa kerap anda menggunakan ubat itu?",
        "ta": "அந்த மருந்தை எவ்வளவு அடிக்கடி பயன்படுத்துகிறீர்கள்?",
        "bn": "আপনি ওই ওষুধটি কতবার ব্যবহার করেন?",
        "tl": "Gaano kadalas mong ginagamit ang gamot na iyon?",
        "id": "Seberapa sering Anda menggunakan obat itu?",
    },
    "reaction": {
        "en": "What reaction did you notice?",
        "zh": "您出现了什么反应？",
        "ms": "Apakah reaksi yang anda perhatikan?",
        "ta": "நீங்கள் என்ன எதிர்வினையைக் கவனித்தீர்கள்?",
        "bn": "আপনি কী প্রতিক্রিয়া লক্ষ্য করেছিলেন?",
        "tl": "Anong reaksiyon ang napansin mo?",
        "id": "Reaksi apa yang Anda alami?",
    },
    "location": {
        "en": "Where do you feel the pain?",
        "zh": "您哪里疼？",
        "ms": "Di manakah anda berasa sakit?",
        "ta": "உங்களுக்கு எங்கு வலிக்கிறது?",
        "bn": "আপনি কোথায় ব্যথা অনুভব করছেন?",
        "tl": "Saan mo nararamdaman ang sakit?",
        "id": "Di mana Anda merasakan nyeri?",
    },
    "onset": {
        "en": "When did the symptom start?",
        "zh": "症状是什么时候开始的？",
        "ms": "Bilakah gejala itu bermula?",
        "ta": "அறிகுறி எப்போது தொடங்கியது?",
        "bn": "উপসর্গটি কখন শুরু হয়েছিল?",
        "tl": "Kailan nagsimula ang sintomas?",
        "id": "Kapan gejala itu mulai muncul?",
    },
}
LABELS = {
    "medicine": "Medicine",
    "dose": "Dose",
    "frequency": "Frequency",
    "location": "Pain location",
    "onset": "Symptom onset",
    "fever": "Fever",
    "cough": "Cough",
    "dizziness": "Dizziness",
    "allergen": "Reported allergen",
    "reaction": "Reported reaction",
    "regular_medicines": "Regular medicines",
    "known_drug_allergies": "Known drug allergies",
    "time": "Time",
    "certainty": "Patient uncertainty",
}


def clarification(validation, language, previous_clarifications=0):
    before = time.perf_counter()
    result = {
        "text": None,
        "target_field": None,
        "language": language,
        "review_status": "development_template_not_independently_reviewed",
        "bounded_limit": 1,
    }
    if not validation["valid"]:
        result["decision"] = "manual_review"
    elif validation["status"] in {"complete", "declined"}:
        result["decision"] = "no_clarification"
    elif previous_clarifications >= 1:
        result["decision"] = "unresolved_after_one_clarification"
    else:
        missing = validation["missing_fields"]
        field = next(
            (
                f
                for f in (
                    "medicine",
                    "dose",
                    "frequency",
                    "reaction",
                    "location",
                    "onset",
                )
                if f in missing
            ),
            None,
        )
        if field is None or language not in TEMPLATES[field]:
            result["decision"] = "manual_review_no_reviewed_template"
        else:
            result.update(
                decision="clarify", target_field=field, text=TEMPLATES[field][language]
            )
    result["seconds"] = round(time.perf_counter() - before, 6)
    return result


def summary(validation):
    before = time.perf_counter()
    if not validation["valid"]:
        text = "Unresolved answer: experimental validation failed; no patient facts accepted. Manual review required."
    else:
        lines = ["Patient-reported candidate; confirmation/manual review required."]
        uncertainty = validation["uncertainty"]
        if uncertainty["explicit"]:
            lines.append(f"Explicit uncertainty: {uncertainty['evidence']}")
        for field, item in validation["fields"].items():
            label = LABELS.get(field, field.replace("_", " "))
            value, assertion = item["value"], item["assertion"]
            if assertion == "present":
                rendered = value
            elif assertion == "absent":
                rendered = "explicitly denied"
            elif assertion == "unknown":
                rendered = "specific detail explicitly unknown"
                if value:
                    rendered += f"; stated generic description: {value}"
            elif assertion == "declined":
                rendered = "patient declined to provide this detail"
            else:
                rendered = "not provided / insufficient detail"
                if value:
                    rendered += f"; stated generic description: {value}"
            line = f"{label}: {rendered}."
            if item["evidence"]:
                line += f" Source: {item['evidence']}"
            lines.append(line)
        text = "\n".join(lines)
    return {
        "text": text,
        "seconds": round(time.perf_counter() - before, 6),
        "clinical_validation_claimed": False,
    }
