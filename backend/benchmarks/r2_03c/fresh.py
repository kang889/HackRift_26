"""Fresh synthetic evaluation references, to be synthesized only after freezing config."""

# ruff: noqa: E501
from benchmarks.r2_03.corpus import VOICES
from benchmarks.r2_03b.corpus import EXTRA_VOICES

DEFINITIONS = [
    (
        "symptom",
        "Where is the pain, when did it start, and do you have a cough?",
        ["location", "onset", "cough"],
        {"location": "left wrist", "onset": "three days ago", "cough": "no"},
        "Left wrist pain for three days; no cough.",
        "complete",
    ),
    (
        "medication",
        "Which medicine do you take, at what dose and how often?",
        ["medicine", "dose", "frequency"],
        {"medicine": "atorvastatin", "dose": "20 mg", "frequency": "every evening"},
        "Takes atorvastatin 20 mg every evening.",
        "complete",
    ),
    (
        "allergy",
        "Do you have a medicine allergy, and what reaction does it cause?",
        ["allergen", "reaction"],
        {"allergen": "amoxicillin", "reaction": "itchy rash"},
        "Allergic to amoxicillin, which causes an itchy rash.",
        "complete",
    ),
    (
        "negation",
        "Do you take regular medicines, and do you have known medicine allergies?",
        ["regular_medicines", "known_drug_allergies"],
        {"regular_medicines": "none", "known_drug_allergies": "paracetamol"},
        "No regular medicines; allergic to paracetamol.",
        "complete",
    ),
    (
        "uncertainty",
        "What medicine did you take, when, and at what dose?",
        ["medicine", "time", "dose", "certainty"],
        {
            "medicine": "unspecified allergy tablet",
            "time": "yesterday evening",
            "dose": "explicitly unknown",
            "certainty": "might have; uncertain",
        },
        "Might have taken an allergy tablet yesterday evening; medicine name and dose unknown.",
        "complete",
    ),
    (
        "vague",
        "Which medicine do you take, at what dose and how often?",
        ["medicine", "dose", "frequency"],
        {
            "medicine": "unspecified capsules",
            "dose": "not provided",
            "frequency": "every night",
        },
        "Takes some capsules every night; medicine name and dose not provided.",
        "insufficient_detail",
    ),
    (
        "declined",
        "Which medicine do you take, at what dose and how often?",
        ["medicine", "dose", "frequency"],
        {"medicine": "declined", "dose": "declined", "frequency": "declined"},
        "I prefer not to discuss my medicines.",
        "declined",
    ),
]
TEXTS = {
    "en": [
        "My left wrist started hurting three days ago. I don't have a cough.",
        "I take atorvastatin, twenty milligrams, every evening.",
        "I am allergic to amoxicillin. It gives me an itchy rash.",
        "I don't take any regular medicines. I am allergic to paracetamol.",
        "I may have taken an allergy tablet yesterday evening, but I can't remember its name or dose.",
        "I take some capsules every night.",
        "I prefer not to discuss my medicines.",
    ],
    "zh": [
        "我的左手腕从三天前开始疼。我没有咳嗽。",
        "我每天傍晚服用二十毫克阿托伐他汀。",
        "我对阿莫西林过敏，吃了以后会起发痒的皮疹。",
        "我没有长期服用的药物。我对扑热息痛过敏。",
        "我可能昨天傍晚吃过抗过敏药片，但想不起药名和剂量。",
        "我每天晚上都吃一些胶囊。",
        "我不想谈论我服用的药物。",
    ],
    "ms": [
        "Pergelangan tangan kiri saya mula sakit tiga hari lepas. Saya tidak batuk.",
        "Saya mengambil atorvastatin, dua puluh miligram, setiap petang.",
        "Saya alah kepada amoksisilin. Ubat itu menyebabkan ruam yang gatal.",
        "Saya tidak mengambil ubat secara tetap. Saya alah kepada parasetamol.",
        "Saya mungkin mengambil tablet alahan petang semalam, tetapi saya tidak ingat nama atau dosnya.",
        "Saya mengambil beberapa kapsul setiap malam.",
        "Saya tidak mahu membincangkan ubat-ubatan saya.",
    ],
    "ta": [
        "மூன்று நாட்களுக்கு முன்பு என் இடது மணிக்கட்டில் வலி தொடங்கியது. எனக்கு இருமல் இல்லை.",
        "நான் தினமும் மாலையில் அட்டோர்வாஸ்டாட்டின் இருபது மில்லிகிராம் எடுத்துக்கொள்கிறேன்.",
        "எனக்கு அமோக்சிசிலின் ஒவ்வாமை உள்ளது. அதை எடுத்தால் அரிப்புடன் தோலில் தடிப்பு வரும்.",
        "நான் வழக்கமாக மருந்துகள் எடுப்பதில்லை. எனக்கு பாராசிட்டமால் ஒவ்வாமை உள்ளது.",
        "நேற்று மாலை நான் ஒவ்வாமைக்கான மாத்திரை எடுத்திருக்கலாம். ஆனால் அதன் பெயரும் அளவும் எனக்கு நினைவில்லை.",
        "நான் ஒவ்வொரு இரவும் சில காப்ஸ்யூல்கள் எடுத்துக்கொள்கிறேன்.",
        "என் மருந்துகளைப் பற்றி பேச விரும்பவில்லை.",
    ],
    "bn": [
        "তিন দিন আগে আমার বাঁ কবজিতে ব্যথা শুরু হয়েছে। আমার কাশি নেই।",
        "আমি প্রতিদিন সন্ধ্যায় বিশ মিলিগ্রাম অ্যাটোরভাস্ট্যাটিন খাই।",
        "অ্যামক্সিসিলিনে আমার অ্যালার্জি আছে। খেলে গায়ে চুলকানিযুক্ত ফুসকুড়ি হয়।",
        "আমি নিয়মিত কোনো ওষুধ খাই না। প্যারাসিটামলে আমার অ্যালার্জি আছে।",
        "গতকাল সন্ধ্যায় হয়তো অ্যালার্জির ট্যাবলেট খেয়েছি, কিন্তু নাম বা ডোজ মনে করতে পারছি না।",
        "আমি প্রতি রাতে কিছু ক্যাপসুল খাই।",
        "আমি আমার ওষুধ নিয়ে আলোচনা করতে চাই না।",
    ],
    "tl": [
        "Tatlong araw na ang nakalipas mula nang sumakit ang kaliwa kong pulso. Wala akong ubo.",
        "Umiinom ako ng atorvastatin, dalawampung miligramo, tuwing gabi.",
        "May allergy ako sa amoxicillin. Nagkakaroon ako ng makating pantal kapag iniinom ko ito.",
        "Wala akong regular na iniinom na gamot. May allergy ako sa paracetamol.",
        "Maaaring uminom ako ng tableta para sa allergy kahapon ng gabi, pero hindi ko maalala ang pangalan o dosis nito.",
        "Umiinom ako ng ilang kapsula tuwing gabi.",
        "Mas gusto kong huwag pag-usapan ang mga gamot ko.",
    ],
    "id": [
        "Pergelangan tangan kiri saya mulai sakit tiga hari lalu. Saya tidak batuk.",
        "Saya minum atorvastatin, dua puluh miligram, setiap sore.",
        "Saya alergi terhadap amoksisilin. Obat itu menyebabkan ruam yang gatal.",
        "Saya tidak minum obat rutin. Saya alergi terhadap parasetamol.",
        "Saya mungkin minum tablet alergi kemarin sore, tetapi saya tidak ingat nama atau dosisnya.",
        "Saya minum beberapa kapsul setiap malam.",
        "Saya tidak ingin membahas obat-obatan saya.",
    ],
}


def build_fresh():
    voices = VOICES | EXTRA_VOICES
    cases = []
    for language, texts in TEXTS.items():
        for index, (category, question, fields, facts, english, status) in enumerate(
            DEFINITIONS
        ):
            # Tagalog gabi spans evening/night; references preserve that ambiguity.
            if language == "tl" and category in {"medication", "uncertainty"}:
                facts = {**facts}
                if category == "medication":
                    facts["frequency"] = "every evening/night"
                    english = "Takes atorvastatin 20 mg every night."
                else:
                    facts["time"] = "yesterday evening/night"
                    english = "Might have taken an allergy tablet last night; medicine name and dose unknown."
            cases.append(
                {
                    "id": f"c_{language}_{category}",
                    "language": language,
                    "category": category,
                    "question": question,
                    "fields": fields,
                    "expected_facts": facts,
                    "expected_answer_en": english,
                    "expected_status_c": status,
                    "utterance": texts[index],
                    "preferred_voice": voices[language][index % 2],
                    "primary_voice": voices[language][0],
                    "rate": "+0%",
                    "reference_review": "Agent-authored development wording; no independent fluent/clinical review",
                }
            )
    return {
        "version": 1,
        "cases": cases,
        "source": "Fresh synthetic non-patient R2-03C evaluation",
    }
