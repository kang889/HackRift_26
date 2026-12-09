"""Versioned intake fields and deterministic validation for direct pain input."""

from dataclasses import replace

from app.survey import Field, Question

INTAKE_VERSION = "0.3-draft"
PAIN_ID = "pain_location_severity"
PAIN_TEXT = {
    "en": "Where does it hurt, and how severe is the pain?",
    "zh": "哪里疼？现在有多疼？",
    "ms": "Di manakah sakitnya, dan seteruk mana sakit itu sekarang?",
    "ta": "எங்கு வலிக்கிறது? இப்போது வலி எவ்வளவு கடுமையாக உள்ளது?",
    "bn": "কোথায় ব্যথা হচ্ছে, আর এখন ব্যথা কতটা তীব্র?",
    "tl": "Saan masakit, at gaano katindi ang sakit ngayon?",
    "id": "Di mana terasa nyeri, dan seberapa berat nyerinya sekarang?",
}
PAIN_CHECK = {
    "en": "Check your selections",
    "zh": "请核对您的选择",
    "ms": "Semak pilihan anda",
    "ta": "உங்கள் தேர்வுகளைச் சரிபார்க்கவும்",
    "bn": "আপনার নির্বাচন যাচাই করুন",
    "tl": "Suriin ang mga pinili mo",
    "id": "Periksa pilihan Anda",
}
CENTRAL = {
    "head": "Head",
    "face": "Face",
    "neck": "Front of neck",
    "chest": "Chest",
    "upper_abdomen": "Upper abdomen",
    "lower_abdomen": "Lower abdomen",
    "pelvis": "Pelvis",
    "back_head": "Back of head",
    "back_neck": "Back of neck",
    "upper_back": "Upper back",
    "lower_back": "Lower back",
}
PAIRED = {
    "shoulder": "shoulder",
    "upper_arm": "upper arm",
    "elbow": "elbow",
    "forearm": "forearm",
    "hand": "wrist or hand",
    "hip": "hip",
    "thigh": "thigh",
    "knee": "knee",
    "shin": "shin",
    "foot": "ankle or foot",
    "shoulder_blade": "shoulder blade",
    "buttock": "buttock",
    "back_thigh": "back of thigh",
    "calf": "calf",
    "heel": "heel",
}
REGIONS = CENTRAL | {
    f"{side}_{part}": f"{side.title()} {label}"
    for side in ("left", "right")
    for part, label in PAIRED.items()
}


def intake_survey(base):
    pain = Question(
        PAIN_ID,
        "pain_map",
        True,
        PAIN_TEXT,
        PAIN_TEXT,
        (
            Field(
                "pain_location", "Pain location", "Selected body regions", "text", True
            ),
            Field(
                "pain_severity",
                "Pain severity",
                "Reported rating from 0 to 10",
                "text",
                True,
            ),
        ),
    )
    index = (
        next(i for i, question in enumerate(base.questions) if question.id == "onset")
        + 1
    )
    return replace(
        base,
        version=INTAKE_VERSION,
        reviewed=False,
        questions=base.questions[:index] + (pain,) + base.questions[index:],
        not_asked=tuple(
            item
            for item in base.not_asked
            if item.casefold()
            not in {
                "symptom location",
                "pain or discomfort severity",
            }
        ),
    )


def pain_fields(regions, location_unknown, severity, severity_unknown):
    if (
        len(set(regions)) != len(regions)
        or any(region not in REGIONS for region in regions)
        or (bool(regions) and location_unknown)
        or (not regions and not location_unknown and severity != 0)
        or (severity is not None) == severity_unknown
    ):
        raise ValueError("invalid_pain_details")
    location = ", ".join(REGIONS[region] for region in regions)
    rating = f"{severity}/10" if severity is not None else ""
    return {
        "pain_location": {
            "assertion": "unknown"
            if location_unknown
            else "present"
            if regions
            else "absent",
            "value": location or None,
            "evidence": location,
            "region_ids": sorted(regions),
        },
        "pain_severity": {
            "assertion": "unknown" if severity_unknown else "present",
            "value": rating or None,
            "evidence": rating,
            "rating": severity,
        },
    }
