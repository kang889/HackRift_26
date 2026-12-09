"""Bounded browser-audio decoding for R2-04; no model or API dependencies."""

import array
import io
import json
import math
import subprocess
import sys
import tempfile
import wave
from dataclasses import dataclass, field
from pathlib import Path

SAMPLE_RATE = 16_000
MIME_CONTAINERS = {
    "audio/webm": "webm",
    "video/webm": "webm",
    "audio/mp4": "mp4",
    "video/mp4": "mp4",
    "audio/x-m4a": "mp4",
    "audio/ogg": "ogg",
    "audio/wav": "wav",
    "audio/wave": "wav",
    "audio/x-wav": "wav",
}
DEMUXERS = {"webm": "matroska", "mp4": "mov", "ogg": "ogg", "wav": "wav"}


class AudioError(ValueError):
    """Stable error code for R1's HTTP adapter; never includes decoder output."""

    def __init__(self, code, http_status=422):
        super().__init__(code)
        self.code = code
        self.http_status = http_status


@dataclass(frozen=True)
class AudioLimits:
    max_bytes: int = 3_000_000
    min_seconds: float = 0.25
    max_seconds: float = 20.0
    probe_timeout: float = 5.0
    decode_timeout: float = 10.0
    silence_dbfs: float = -50.0
    active_frame_dbfs: float = -45.0
    min_active_seconds: float = 0.1

    def __post_init__(self):
        if not (
            self.max_bytes > 0
            and 0 < self.min_seconds <= self.max_seconds <= 60
            and self.probe_timeout > 0
            and self.decode_timeout > 0
            and self.min_active_seconds > 0
            and math.isfinite(self.silence_dbfs)
            and math.isfinite(self.active_frame_dbfs)
        ):
            raise ValueError("Invalid audio limits")


@dataclass(frozen=True)
class NormalizedAudio:
    wav_bytes: bytes = field(repr=False)
    pcm_s16le: bytes = field(repr=False)
    duration_seconds: float
    rms_dbfs: float
    sample_rate: int = SAMPLE_RATE
    channels: int = 1


def _levels_python(pcm, frame_size, threshold_power):
    """Input: PCM + frame size + threshold | Action: pure-Python energy |
    Output: (sample count, total power, active samples)."""
    samples = array.array("h")
    samples.frombytes(pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples:
        return 0, 0.0, 0
    power = sum(value * value for value in samples) / len(samples)
    active = 0
    for start in range(0, len(samples), frame_size):
        frame = samples[start : start + frame_size]
        if sum(value * value for value in frame) / len(frame) >= threshold_power:
            active += len(frame)
    return len(samples), power, active


def _levels_numpy(np, pcm, frame_size, threshold_power):
    """Input: numpy + PCM + frame size + threshold | Action: same integer sums
    vectorised | Output: (sample count, total power, active samples)."""
    if len(pcm) % 2:
        raise ValueError("bytes length not a multiple of item size")
    squares = np.frombuffer(pcm, dtype="<i2").astype(np.int64) ** 2
    if not squares.size:
        return 0, 0.0, 0
    power = int(squares.sum()) / squares.size
    starts = np.arange(0, squares.size, frame_size)
    sums = np.add.reduceat(squares, starts)
    lengths = np.diff(np.append(starts, squares.size))
    active = int(lengths[sums / lengths >= threshold_power].sum())
    return int(squares.size), power, active


def signal_level(pcm, limits):
    """Energy heuristic only; it cannot distinguish speech from background noise."""
    frame_size = SAMPLE_RATE // 50  # 20 ms
    threshold_power = 32768**2 * 10 ** (limits.active_frame_dbfs / 10)
    try:
        import numpy as np  # Present in the AI images; R1's image falls back.
    except ImportError:
        np = None
    if np is None:
        count, power, active = _levels_python(pcm, frame_size, threshold_power)
    else:
        count, power, active = _levels_numpy(np, pcm, frame_size, threshold_power)
    if not count:
        raise AudioError("empty_audio")
    dbfs = 10 * math.log10(power / (32768**2)) if power else -math.inf
    if dbfs < limits.silence_dbfs or active / SAMPLE_RATE < limits.min_active_seconds:
        raise AudioError("silent_or_too_quiet_audio")
    return dbfs


class AudioPreprocessor:
    def __init__(
        self, limits=None, *, ffmpeg="ffmpeg", ffprobe="ffprobe", temp_root=None
    ):
        self.limits = limits or AudioLimits()
        self.ffmpeg = str(ffmpeg)
        self.ffprobe = str(ffprobe)
        self.temp_root = temp_root

    @staticmethod
    def _container(data):
        if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
            return "wav"
        if data[:4] == b"\x1a\x45\xdf\xa3":
            return "webm"
        if data[4:8] == b"ftyp":
            return "mp4"
        if data[:4] == b"OggS":
            return "ogg"
        raise AudioError("unsupported_audio_container", 415)

    @staticmethod
    def _run(command, timeout):
        try:
            result = subprocess.run(
                command, capture_output=True, timeout=timeout, check=False
            )
        except FileNotFoundError as exc:
            raise AudioError("audio_decoder_unavailable", 503) from exc
        except subprocess.TimeoutExpired as exc:
            raise AudioError("audio_decode_timeout") from exc
        except OSError as exc:
            raise AudioError("audio_decoder_unavailable", 503) from exc
        if result.returncode:
            raise AudioError("invalid_or_corrupt_audio")
        return result.stdout

    def normalize(
        self, data: bytes, content_type: str | None = None
    ) -> NormalizedAudio:
        if not isinstance(data, bytes) or not data:
            raise AudioError("empty_audio")
        if len(data) > self.limits.max_bytes:
            raise AudioError("audio_too_large", 413)
        container = self._container(data)
        mime = (content_type or "").split(";", 1)[0].strip().lower()
        if mime and mime != "application/octet-stream":
            if MIME_CONTAINERS.get(mime) != container:
                raise AudioError("unsupported_or_mismatched_audio_mime", 415)
        # Fixed names, argv-only subprocesses, forced demuxer and local protocols.
        # This prevents a disguised playlist from requesting remote resources.
        with tempfile.TemporaryDirectory(
            dir=self.temp_root, prefix="voice-audio-"
        ) as tmp:
            source = Path(tmp) / ("input." + container)
            target = Path(tmp) / "normalized.wav"
            source.write_bytes(data)
            probe = self._run(
                [
                    self.ffprobe,
                    "-v",
                    "error",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-f",
                    DEMUXERS[container],
                    "-i",
                    str(source),
                    "-show_entries",
                    "format=duration:stream=codec_type,codec_name",
                    "-of",
                    "json",
                ],
                self.limits.probe_timeout,
            )
            try:
                info = json.loads(probe)
                streams = info["streams"]
                if len(streams) != 1 or streams[0]["codec_type"] != "audio":
                    raise AudioError("audio_only_single_stream_required", 415)
                codec = streams[0]["codec_name"]
                supported = (
                    codec.startswith("pcm_")
                    if container == "wav"
                    else codec
                    in ({"aac"} if container == "mp4" else {"opus", "vorbis"})
                )
                if not supported:
                    raise AudioError("unsupported_audio_codec", 415)
                duration = info.get("format", {}).get("duration")
                if duration is not None:
                    seconds = float(duration)
                    if not math.isfinite(seconds) or seconds <= 0:
                        raise AudioError("invalid_audio_duration")
                    if seconds > self.limits.max_seconds + 0.001:
                        raise AudioError("audio_too_long")
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                if isinstance(exc, AudioError):
                    raise
                raise AudioError("invalid_or_corrupt_audio") from exc
            self._run(
                [
                    self.ffmpeg,
                    "-nostdin",
                    "-v",
                    "error",
                    "-xerror",
                    "-err_detect",
                    "explode",
                    "-protocol_whitelist",
                    "file,pipe",
                    "-threads",
                    "1",
                    "-f",
                    DEMUXERS[container],
                    "-i",
                    str(source),
                    "-map",
                    "0:a:0",
                    "-vn",
                    "-sn",
                    "-dn",
                    # Decode a little beyond the limit, then REJECT overlong output.
                    # Never accept a silently truncated long answer.
                    "-t",
                    str(self.limits.max_seconds + 0.1),
                    "-ac",
                    "1",
                    "-ar",
                    str(SAMPLE_RATE),
                    "-c:a",
                    "pcm_s16le",
                    "-f",
                    "wav",
                    "-y",
                    str(target),
                ],
                self.limits.decode_timeout,
            )
            try:
                wav_bytes = target.read_bytes()
                with wave.open(io.BytesIO(wav_bytes), "rb") as wav:
                    if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (
                        SAMPLE_RATE,
                        1,
                        2,
                    ) or wav.getcomptype() != "NONE":
                        raise AudioError("invalid_normalized_audio")
                    frame_count = wav.getnframes()
                    pcm = wav.readframes(frame_count)
                if len(pcm) != frame_count * 2:
                    raise AudioError("truncated_normalized_audio")
            except (OSError, EOFError, wave.Error) as exc:
                raise AudioError("invalid_normalized_audio") from exc
            seconds = len(pcm) / (2 * SAMPLE_RATE)
            if seconds < self.limits.min_seconds:
                raise AudioError("audio_too_short")
            if seconds > self.limits.max_seconds + 0.001:
                raise AudioError("audio_too_long")
            level = signal_level(pcm, self.limits)
            return NormalizedAudio(wav_bytes, pcm, seconds, level)
