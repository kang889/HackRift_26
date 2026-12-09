"""Conservative LID-only signal conditioning; no learned VAD or denoising model.

This cannot prove that sound is speech. It suppresses DC/low rumble, ignores
brief energy spikes, and prefers speech above a steady background when present.
Internal pauses and original timing are preserved; questionnaire audio is untouched.
"""

import array
import math
import sys
from dataclasses import dataclass, field

from app.audio import SAMPLE_RATE, AudioError, signal_level


@dataclass(frozen=True)
class LanguageAudio:
    pcm: bytes = field(repr=False)
    active_seconds: float
    clipped_fraction: float


def _sustained(powers, threshold):
    active = [power >= threshold for power in powers]
    # A tap/click alone must not fill the active-speech budget (60 ms minimum).
    start = 0
    while start < len(active):
        if not active[start]:
            start += 1
            continue
        end = start + 1
        while end < len(active) and active[end]:
            end += 1
        if end - start < 3:
            active[start:end] = [False] * (end - start)
        start = end
    return active


def prepare_language_audio(pcm, limits):
    signal_level(pcm, limits)
    source = array.array("h")
    source.frombytes(pcm)
    if sys.byteorder != "little":
        source.byteswap()
    # One-pole 70 Hz high pass: no gain boost, spectral subtraction or gating
    # of individual phonemes. The classifier still hears the internal pauses.
    alpha = math.exp(-math.tau * 70 / SAMPLE_RATE)
    previous_input = previous_output = 0.0
    samples = array.array("h")
    for value in source:
        previous_output = alpha * (previous_output + value - previous_input)
        previous_input = value
        samples.append(max(-32768, min(32767, round(previous_output))))
    size = SAMPLE_RATE // 50
    powers = [
        sum(x * x for x in samples[i : i + size]) / len(samples[i : i + size])
        for i in range(0, len(samples), size)
    ]
    absolute = 32768**2 * 10 ** (limits.active_frame_dbfs / 10)
    floor = sorted(powers)[int((len(powers) - 1) * 0.2)]
    contrast = _sustained(powers, max(absolute, floor * 2.5))  # about 4 dB
    # A constant-volume voice can lack a quiet reference. In that case retain
    # the absolute gate instead of declaring a noisy room unusable.
    active = contrast if sum(contrast) >= 30 else _sustained(powers, absolute)
    if not any(active):
        raise AudioError("silent_or_too_quiet_audio")
    width = min(250, len(active))
    count = sum(active[:width])
    best, highest = 0, count
    for end in range(width, len(active)):
        count += active[end] - active[end - width]
        if count > highest:
            best, highest = end - width + 1, count
    indices = [i for i in range(best, best + width) if active[i]]
    start = max(best, indices[0] - 5) * size
    end = min(len(samples), min(best + width, indices[-1] + 6) * size)
    seconds = (
        sum(
            min(size, len(samples) - i * size)
            for i in range(best, best + width)
            if active[i]
        )
        / SAMPLE_RATE
    )
    if seconds < 0.6 or end - start < 0.8 * SAMPLE_RATE:
        raise AudioError("language_sample_too_short")
    selected = samples[start:end]
    output = _little_endian(selected)
    signal_level(output, limits)
    clipped = sum(abs(x) >= 32760 for x in source[start:end]) / (end - start)
    return LanguageAudio(output, seconds, clipped)


def _little_endian(samples):
    if sys.byteorder != "little":
        samples.byteswap()
    return samples.tobytes()
