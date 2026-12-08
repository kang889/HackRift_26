"""Additional fictional speech references declared before comparative inference."""

# ruff: noqa: E501
# Literal reference utterances remain intact for independent linguistic review.
from copy import deepcopy

from benchmarks.r2_03.corpus import SCENARIOS

EXTRA_VOICES = {
    "bn": ["bn-BD-NabanitaNeural", "bn-BD-PradeepNeural"],
    "tl": ["fil-PH-BlessicaNeural", "fil-PH-AngeloNeural"],
    "id": ["id-ID-GadisNeural", "id-ID-ArdiNeural"],
}
UTTERANCES = {
    "bn": [
        "গতকাল থেকে আমার বাঁ হাঁটুতে ব্যথা হচ্ছে। আমার জ্বর নেই।",
        "আমি দিনে দুবার পাঁচশো মিলিগ্রাম মেটফরমিন খাই।",
        "পেনিসিলিনে আমার অ্যালার্জি আছে। খেলে গায়ে ফুসকুড়ি হয়।",
        "আমি নিয়মিত কোনো ওষুধ খাই না। আমার জানা মতে কোনো ওষুধে অ্যালার্জি নেই।",
        "আমার মনে হয় আজ সকালে ব্যথার ওষুধ খেয়েছি, কিন্তু নাম বা ডোজ জানি না।",
        "আমি প্রতিদিন কিছু ট্যাবলেট খাই।",
    ],
    "tl": [
        "Masakit ang kaliwa kong tuhod mula kahapon. Wala akong lagnat.",
        "Umiinom ako ng metformin, limang daang miligramo, dalawang beses sa isang araw.",
        "May allergy ako sa penicillin. Nagkakaroon ako ng pantal kapag iniinom ko ito.",
        "Wala akong regular na iniinom na gamot. Wala rin akong alam na allergy sa gamot.",
        "Sa tingin ko uminom ako ng gamot sa sakit kaninang umaga, pero hindi ko alam ang pangalan o dosis.",
        "Umiinom ako ng ilang tableta araw-araw.",
    ],
    "id": [
        "Lutut kiri saya sakit sejak kemarin. Saya tidak demam.",
        "Saya minum metformin, lima ratus miligram, dua kali sehari.",
        "Saya alergi terhadap penisilin. Saya mengalami ruam setelah meminumnya.",
        "Saya tidak minum obat rutin. Saya tidak memiliki alergi obat yang saya ketahui.",
        "Sepertinya saya minum obat pereda nyeri tadi pagi, tetapi saya tidak tahu nama atau dosisnya.",
        "Saya minum beberapa tablet setiap hari.",
    ],
}


def extra_cases():
    cases = []
    for language, utterances in UTTERANCES.items():
        for index, (scenario, utterance) in enumerate(
            zip(SCENARIOS, utterances, strict=True)
        ):
            case = deepcopy(scenario)
            case.update(
                id=f"{language}_{scenario['category']}",
                language=language,
                utterance=utterance,
                preferred_voice=EXTRA_VOICES[language][index % 2],
                primary_voice=EXTRA_VOICES[language][0],
                rate="+0%" if index % 2 == 0 else "-5%",
                reference_review="Agent-authored; independent fluent/clinical review pending",
            )
            cases.append(case)
    return cases


def inference_cases(cases):
    """No source text, clinical reference, category or expected output in model input."""
    return [{"id": case["id"], "language": case["language"]} for case in cases]
