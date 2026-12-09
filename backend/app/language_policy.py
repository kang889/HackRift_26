"""Versioned, offline-tunable language suggestion thresholds, never auto-confirm."""

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class LanguagePolicy:
    threshold: float = 0.75
    min_margin: float = 0.15
    short_threshold: float = 0.85
    short_margin: float = 0.20
    short_seconds: float = 1.6

    def __post_init__(self):
        for value in (
            self.threshold,
            self.min_margin,
            self.short_threshold,
            self.short_margin,
        ):
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 1
            ):
                raise ValueError("Invalid language confidence threshold")
        if (
            not isinstance(self.short_seconds, (int, float))
            or isinstance(self.short_seconds, bool)
            or not math.isfinite(self.short_seconds)
            or not 0 < self.short_seconds <= 5
        ):
            raise ValueError("Invalid short-speech duration")
        if self.short_threshold < self.threshold or self.short_margin < self.min_margin:
            raise ValueError("Short speech must not use weaker confidence gates")

    def accepts(self, score, runner_up, seconds):
        short = seconds < self.short_seconds
        threshold = self.short_threshold if short else self.threshold
        margin = self.short_margin if short else self.min_margin
        return score >= threshold and (runner_up is None or score - runner_up >= margin)

    @classmethod
    def from_file(cls, path):
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if raw.get("version") != 1 or set(raw) != {"version", "policy"}:
            raise ValueError("Invalid language policy file")
        return cls(**raw["policy"])

    def document(self):
        return {"version": 1, "policy": asdict(self)}
