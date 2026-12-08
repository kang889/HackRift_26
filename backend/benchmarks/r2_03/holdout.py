"""Fresh fictional cases declared before the repair experiment; no model tuning data."""

# ruff: noqa: E501
from benchmarks.r2_03.corpus import VOICES

DEFINITIONS = [
    (
        "symptom",
        "Where is the pain, when did it start, and do you have a cough?",
        ["location", "onset", "cough"],
        {"location": "right ankle", "onset": "two days ago", "cough": "no"},
        "Right ankle pain for two days; no cough.",
        "ok",
    ),
    (
        "medication",
        "Which medicine do you take, at what dose and how often?",
        ["medicine", "dose", "frequency"],
        {"medicine": "amlodipine", "dose": "5 mg", "frequency": "once every morning"},
        "Takes amlodipine 5 mg once every morning.",
        "ok",
    ),
    (
        "allergy",
        "Do you have a medicine allergy, and what reaction does it cause?",
        ["allergen", "reaction"],
        {"allergen": "aspirin", "reaction": "lip swelling"},
        "Aspirin allergy causes lip swelling.",
        "ok",
    ),
    (
        "negation",
        "Do you take regular medicines, and do you have any known medicine allergies?",
        ["regular_medicines", "known_drug_allergies"],
        {"regular_medicines": "none", "known_drug_allergies": "ibuprofen"},
        "No regular medicines; allergic to ibuprofen.",
        "ok",
    ),
    (
        "uncertainty",
        "When did you last take medicine, which medicine was it, and what dose?",
        ["medicine", "time", "dose", "certainty"],
        {
            "medicine": "unspecified antibiotic",
            "time": "last night",
            "dose": "unknown",
            "certainty": "possible use; not certain",
        },
        "Might have taken an antibiotic last night; name and dose unknown.",
        "ok",
    ),
    (
        "vague",
        "Which medicine is in your inhaler, what dose do you use, and how often?",
        ["medicine", "dose", "frequency"],
        {
            "medicine": "unspecified inhaler",
            "dose": "not provided",
            "frequency": "every morning",
        },
        "Uses an unspecified inhaler every morning; medicine name and dose not provided.",
        "vague",
    ),
]

UTTERANCES = {
    "en": [
        "My right ankle started hurting two days ago. I do not have a cough.",
        "I take amlodipine, five milligrams, once every morning.",
        "I am allergic to aspirin. It makes my lips swell.",
        "I do not take regular medicines. I am allergic to ibuprofen.",
        "I might have taken an antibiotic last night, but I do not know its name or dose.",
        "I use an inhaler every morning.",
    ],
    "zh": [
        "我的右脚踝从前天开始疼。我没有咳嗽。",
        "我每天早上服用一次氨氯地平，每次五毫克。",
        "我对阿司匹林过敏，吃了以后嘴唇会肿。",
        "我没有长期服用的药物。我对布洛芬过敏。",
        "我可能昨天晚上吃过抗生素，但不知道药名和剂量。",
        "我每天早上都用一个吸入器。",
    ],
    "ms": [
        "Buku lali kanan saya mula sakit dua hari lepas. Saya tidak batuk.",
        "Saya mengambil amlodipine, lima miligram, sekali setiap pagi.",
        "Saya alah kepada aspirin. Bibir saya menjadi bengkak apabila mengambilnya.",
        "Saya tidak mengambil ubat secara tetap. Saya alah kepada ibuprofen.",
        "Saya mungkin mengambil antibiotik malam tadi, tetapi saya tidak tahu nama atau dosnya.",
        "Saya menggunakan alat sedut setiap pagi.",
    ],
    "ta": [
        "இரண்டு நாட்களுக்கு முன்பு என் வலது கணுக்காலில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை.",
        "நான் அம்லோடிபின் ஐந்து மில்லிகிராம் தினமும் காலையில் ஒரு முறை எடுத்துக்கொள்கிறேன்.",
        "எனக்கு ஆஸ்பிரின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் என் உதடுகள் வீங்கும்.",
        "நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு ஐபுபுரோஃபன் ஒவ்வாமை உள்ளது.",
        "நேற்று இரவு நான் ஒரு ஆன்டிபயாட்டிக் எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.",
        "நான் தினமும் காலையில் ஒரு இன்ஹேலர் பயன்படுத்துகிறேன்.",
    ],
}


def build_holdout():
    cases = []
    for language, texts in UTTERANCES.items():
        for index, (category, question, fields, facts, answer, status) in enumerate(
            DEFINITIONS
        ):
            cases.append(
                {
                    "id": f"fresh_{language}_{category}",
                    "category": category,
                    "language": language,
                    "utterance": texts[index],
                    "question": question,
                    "fields": fields,
                    "completeness_rule": "Required fields must be stated or explicitly unknown. A generic medicine or device description without its name needs one name clarification; explicit uncertainty and unknown name/dose are valid complete answers.",
                    "expected_facts": facts,
                    "expected_answer_en": answer,
                    "expected_status": status,
                    "preferred_voice": VOICES[language][(index + 1) % 2],
                    "primary_voice": VOICES[language][0],
                    "rate": "+5%" if index % 2 else "-5%",
                }
            )
    return {
        "version": 1,
        "source": "Fresh synthetic fictional holdout; no independent clinical/fluent review",
        "cases": cases,
    }
