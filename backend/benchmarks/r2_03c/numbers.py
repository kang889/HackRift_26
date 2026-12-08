"""Limited English cardinal/unit normalization for experimental evidence checks."""

import re
from decimal import Decimal

SMALL = dict(
    zip(
        (
            "zero one two three four five six seven eight nine ten eleven twelve "
            "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
        ).split(),
        range(20),
        strict=True,
    )
)
SMALL.update(
    dict(
        zip(
            "twenty thirty forty fifty sixty seventy eighty ninety".split(),
            range(20, 100, 10),
            strict=True,
        )
    )
)
UNITS = {
    "mg": ("mass_mg", Decimal(1)),
    "milligram": ("mass_mg", Decimal(1)),
    "milligrams": ("mass_mg", Decimal(1)),
    "g": ("mass_mg", Decimal(1000)),
    "gram": ("mass_mg", Decimal(1000)),
    "grams": ("mass_mg", Decimal(1000)),
    "mcg": ("mass_mg", Decimal(".001")),
    "µg": ("mass_mg", Decimal(".001")),
    "μg": ("mass_mg", Decimal(".001")),
    "microgram": ("mass_mg", Decimal(".001")),
    "micrograms": ("mass_mg", Decimal(".001")),
    "ml": ("volume_ml", Decimal(1)),
    "millilitre": ("volume_ml", Decimal(1)),
    "millilitres": ("volume_ml", Decimal(1)),
    "milliliter": ("volume_ml", Decimal(1)),
    "milliliters": ("volume_ml", Decimal(1)),
}
for unit in ("tablet", "capsule", "puff", "drop", "unit"):
    UNITS[unit] = (unit, Decimal(1))
    UNITS[unit + "s"] = (unit, Decimal(1))


def cardinal(words):
    total = current = 0
    for word in words:
        if word in SMALL:
            current += SMALL[word]
        elif word == "hundred":
            current = (current or 1) * 100
        elif word == "thousand":
            total += (current or 1) * 1000
            current = 0
    return str(total + current)


def numeral_text(text):
    tokens = re.findall(r"[a-zµμ]+|\d+(?:\.\d+)?|[^\w\s]", text.lower())
    output = []
    index = 0
    number_words = set(SMALL) | {"hundred", "thousand"}
    while index < len(tokens):
        if tokens[index] not in number_words:
            output.append(tokens[index])
            index += 1
            continue
        group = []
        while index < len(tokens):
            token = tokens[index]
            if token in number_words:
                group.append(token)
                index += 1
            elif (
                token == "and"
                and index + 1 < len(tokens)
                and tokens[index + 1] in number_words
            ):
                index += 1
            elif (
                token == "-"
                and index + 1 < len(tokens)
                and tokens[index + 1] in number_words
            ):
                index += 1
            else:
                break
        output.append(cardinal(group))
    return " ".join(output)


def measurements(text):
    units = "|".join(sorted(UNITS, key=len, reverse=True))
    found = []
    for match in re.finditer(
        rf"(?<!\w)(\d+(?:\.\d+)?)\s*({units})\b", numeral_text(text)
    ):
        dimension, multiplier = UNITS[match[2]]
        found.append((dimension, Decimal(match[1]) * multiplier))
    return found
