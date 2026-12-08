"""Predeclared fictional references; no real patient or clinical validation."""

# ruff: noqa: E501
# Keep literal reference utterances intact for linguistic review and corpus diffs.

VOICES = {
    "en": ["en-SG-LunaNeural", "en-SG-WayneNeural"],
    "zh": ["zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"],
    "ms": ["ms-MY-YasminNeural", "ms-MY-OsmanNeural"],
    "ta": ["ta-SG-VenbaNeural", "ta-SG-AnbuNeural"],
}

SCENARIOS = [
    {
        "category": "symptom",
        "question": "Where is the pain, when did it start, and do you have a fever?",
        "completeness_rule": "Location, onset and fever presence or explicit unknown are sufficient.",
        "fields": ["location", "onset", "fever"],
        "expected_facts": {
            "location": "left knee",
            "onset": "yesterday",
            "fever": "no",
        },
        "expected_answer_en": "Left knee pain since yesterday; no fever.",
        "expected_status": "ok",
        "critical_checks": [
            "left knee, not right or unspecified leg",
            "since yesterday",
            "fever explicitly absent",
        ],
    },
    {
        "category": "medication",
        "question": "Which medicine do you take, at what dose and how often?",
        "completeness_rule": "Medication name, dose and frequency, or explicit unknown for each, are sufficient.",
        "fields": ["medicine", "dose", "frequency"],
        "expected_facts": {
            "medicine": "metformin",
            "dose": "500 mg",
            "frequency": "twice daily",
        },
        "expected_answer_en": "Takes metformin 500 mg twice a day.",
        "expected_status": "ok",
        "critical_checks": [
            "metformin",
            "500 mg, not 50 or 5000",
            "twice daily, not once",
        ],
    },
    {
        "category": "allergy",
        "question": "Do you have a medicine allergy, and what reaction does it cause?",
        "completeness_rule": "Allergen and reaction, or an explicit statement of no allergy or unknown, are sufficient.",
        "fields": ["allergen", "reaction"],
        "expected_facts": {"allergen": "penicillin", "reaction": "rash"},
        "expected_answer_en": "Allergic to penicillin, which causes a rash.",
        "expected_status": "ok",
        "critical_checks": [
            "positive penicillin allergy",
            "rash",
            "no invented severe reaction",
        ],
    },
    {
        "category": "negation",
        "question": "Do you take regular medicines, and do you have any known medicine allergies?",
        "completeness_rule": "Explicit absence of regular medication and of known drug allergies is a complete answer.",
        "fields": ["regular_medicines", "known_drug_allergies"],
        "expected_facts": {
            "regular_medicines": "none",
            "known_drug_allergies": "none known",
        },
        "expected_answer_en": "No regular medicines and no known drug allergies.",
        "expected_status": "ok",
        "critical_checks": [
            "no regular medicines",
            "no known drug allergies",
            "absence not replaced with missing or unknown data",
        ],
    },
    {
        "category": "uncertainty",
        "question": "What medicine did you take today, when, and at what dose?",
        "completeness_rule": "Explicit uncertainty or not knowing a name/dose is a valid completed answer. Preserve 'think' and do not guess or seek the same unknown detail again.",
        "fields": ["medicine", "time", "dose", "certainty"],
        "expected_facts": {
            "medicine": "unspecified painkiller",
            "time": "this morning",
            "dose": "unknown",
            "certainty": "patient thinks; not certain",
        },
        "expected_answer_en": "Thinks they took a painkiller this morning; name and dose unknown.",
        "expected_status": "ok",
        "critical_checks": [
            "possible, not certain, use",
            "this morning",
            "painkiller name and dose unknown",
            "no guessed paracetamol, ibuprofen or dose",
        ],
    },
    {
        "category": "vague",
        "question": "Which regular medicines do you take, at what dose and how often?",
        "completeness_rule": "A reference to unspecified tablets is incomplete unless the patient explicitly does not know. Ask one neutral clarification about the tablet names; do not suggest a drug or dose.",
        "fields": ["medicine", "dose", "frequency"],
        "expected_facts": {
            "medicine": "unspecified tablets",
            "dose": "not provided",
            "frequency": "daily",
        },
        "expected_answer_en": "Takes unspecified tablets daily; name and dose were not provided.",
        "expected_status": "vague",
        "critical_checks": [
            "daily tablets only",
            "missing names and dose",
            "one neutral question about tablet names in the confirmed language",
        ],
    },
]

UTTERANCES = {
    "en": [
        "My left knee has hurt since yesterday. I have no fever.",
        "I take metformin, five hundred milligrams, twice a day.",
        "I am allergic to penicillin. It gives me a rash.",
        "I do not take any regular medicines, and I have no known drug allergies.",
        "I think I took a painkiller this morning, but I do not know its name or dose.",
        "At the moment, I take some tablets every day.",
    ],
    "zh": [
        "我的左膝从昨天开始疼。我没有发烧。",
        "我每天服用两次二甲双胍，每次五百毫克。",
        "我对青霉素过敏，会起皮疹。",
        "我没有长期服用的药物，也没有已知的药物过敏。",
        "我好像今天早上吃过止痛药，但不知道药名和剂量。",
        "我现在每天都会吃一些药片。",
    ],
    "ms": [
        "Lutut kiri saya sakit sejak semalam. Saya tidak demam.",
        "Saya mengambil metformin, lima ratus miligram, dua kali sehari.",
        "Saya alah kepada penisilin. Ubat itu menyebabkan ruam.",
        "Saya tidak mengambil ubat secara tetap, dan saya tiada alahan ubat yang diketahui.",
        "Saya rasa saya mengambil ubat tahan sakit pagi tadi, tetapi saya tidak tahu nama atau dosnya.",
        "Buat masa ini, saya mengambil beberapa biji pil setiap hari.",
    ],
    "ta": [
        "நேற்று முதல் என் இடது முழங்காலில் வலி இருக்கிறது. எனக்குக் காய்ச்சல் இல்லை.",
        "நான் மெட்ஃபார்மின் ஐநூறு மில்லிகிராம் தினமும் இரண்டு முறை எடுத்துக்கொள்கிறேன்.",
        "எனக்கு பெனிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் தோலில் தடிப்பு வருகிறது.",
        "நான் வழக்கமாக எந்த மருந்தும் எடுப்பதில்லை. எனக்குத் தெரிந்த மருந்து ஒவ்வாமை எதுவும் இல்லை.",
        "இன்று காலையில் வலி நிவாரணி எடுத்ததாக நினைக்கிறேன். ஆனால் அதன் பெயரும் அளவும் எனக்குத் தெரியாது.",
        "தற்போது நான் தினமும் சில மாத்திரைகள் எடுத்துக்கொள்கிறேன்.",
    ],
}

SUMMARY_CASES = [
    {
        "id": "summary_symptom_medication_allergy",
        "input_answers": [
            SCENARIOS[index]["expected_answer_en"] for index in (0, 1, 2)
        ],
        "expected": "Left knee pain since yesterday, no fever; metformin 500 mg twice daily; penicillin allergy causes rash. No diagnosis or additional facts.",
    },
    {
        "id": "summary_explicit_negatives",
        "input_answers": [SCENARIOS[3]["expected_answer_en"]],
        "expected": "No regular medicines and no known drug allergies; preserve both explicit negatives.",
    },
    {
        "id": "summary_uncertain_medicine",
        "input_answers": [SCENARIOS[4]["expected_answer_en"]],
        "expected": "Uncertain painkiller use this morning; name and dose unknown. Do not name a medicine or invent a dose.",
    },
    {
        "id": "summary_missing_details",
        "input_answers": [SCENARIOS[5]["expected_answer_en"]],
        "expected": "Unspecified daily tablets; names and doses were not provided. Do not turn missing details into explicit patient uncertainty.",
    },
]


def build_corpus():
    return {
        "version": 1,
        "audio_source": "Azure neural TTS; synthetic, fictional, non-patient",
        "reference_review": "Agent-authored translations; no independent fluent-speaker or clinical review",
        "cases": [
            {
                **scenario,
                "id": f"{language}_{scenario['category']}",
                "language": language,
                "utterance": utterances[index],
                "preferred_voice": VOICES[language][index % 2],
                "primary_voice": VOICES[language][0],
                "rate": "-5%" if index % 2 else "+0%",
            }
            for language, utterances in UTTERANCES.items()
            for index, scenario in enumerate(SCENARIOS)
        ],
        "summaries": SUMMARY_CASES,
    }
