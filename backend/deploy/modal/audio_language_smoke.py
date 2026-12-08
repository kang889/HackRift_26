"""R2-04 one-shot CPU-only codec and cached SpeechBrain integration check."""

import hashlib
import json
import time
from pathlib import Path

import modal

from modal_app import runtime_image, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-04-audio-language")
image = runtime_image.add_local_python_source(
    "app", "model_runtime", "modal_app"
).add_local_file(BACKEND / "model_runtime/model-pins.json", "/opt/model-pins.json")


@app.function(
    image=image,
    volumes={"/models": weights},
    gpu=None,
    cpu=4,
    memory=4096,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=180,
    retries=0,
)
def smoke(audios):
    import io
    import subprocess
    import tempfile
    import wave
    from dataclasses import asdict

    from app.audio import AudioError, AudioPreprocessor
    from app.language_id import LanguageIdentifier, SpeechBrainCPUClassifier

    processor = AudioPreprocessor()
    output = {
        "gpu_allocated": False,
        "model_downloads": False,
        "fixture_kind": "existing fictional Azure TTS; not real-speaker/browser QA",
        "codec_results": [],
        "rejections": [],
        "language_results": [],
    }
    with tempfile.TemporaryDirectory(prefix="r2-04-check-") as tmp:
        directory = Path(tmp)
        processor.temp_root = directory
        source = directory / "fixture.wav"
        source.write_bytes(audios["en"])
        formats = [
            ("webm", "audio/webm;codecs=opus", "libopus"),
            ("mp4", "audio/mp4;codecs=mp4a.40.2", "aac"),
            ("ogg", "audio/ogg;codecs=vorbis", "libvorbis"),
            ("wav", "audio/wav", "pcm_s24le"),
        ]
        for extension, mime, codec in formats:
            encoded = directory / ("encoded." + extension)
            subprocess.run(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-v",
                    "error",
                    "-i",
                    str(source),
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-c:a",
                    codec,
                    "-y",
                    str(encoded),
                ],
                check=True,
                capture_output=True,
                timeout=15,
            )
            started = time.perf_counter()
            normalized = processor.normalize(encoded.read_bytes(), mime)
            with wave.open(io.BytesIO(normalized.wav_bytes)) as wav:
                parameters = [
                    wav.getframerate(),
                    wav.getnchannels(),
                    wav.getsampwidth(),
                ]
            if parameters != [16000, 1, 2]:
                raise RuntimeError("Incorrect normalized format")
            output["codec_results"].append(
                {
                    "input_container": extension,
                    "input_codec": codec,
                    "input_sample_rate": 48000,
                    "input_channels": 2,
                    "output_parameters": parameters,
                    "duration_seconds": normalized.duration_seconds,
                    "conversion_seconds": round(time.perf_counter() - started, 4),
                }
            )
        silent = io.BytesIO()
        with wave.open(silent, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(32000))
        for name, data, mime in [
            ("empty", b"", "audio/wav"),
            ("oversized", b"x" * 3_000_001, "audio/wav"),
            ("silent", silent.getvalue(), "audio/wav"),
            ("corrupted", b"RIFFxxxxWAVEinvalid", "audio/wav"),
            ("mismatched_mime", audios["en"], "audio/mp4"),
        ]:
            try:
                processor.normalize(data, mime)
            except AudioError as exc:
                output["rejections"].append({"case": name, "code": exc.code})
            else:
                raise RuntimeError("Invalid audio was accepted: " + name)
        started = time.perf_counter()
        classifier = SpeechBrainCPUClassifier.from_cache(
            pins_path="/opt/model-pins.json", work_dir=directory / "classifier-links"
        )
        output["classifier_load_seconds"] = round(time.perf_counter() - started, 4)
        output["parameter_devices"] = sorted(
            {str(p.device) for p in classifier.classifier.parameters()}
        )
        identifier = LanguageIdentifier(classifier)
        for expected, data in audios.items():
            normalized = processor.normalize(data, "audio/wav")
            started = time.perf_counter()
            result = identifier.detect(normalized)
            output["language_results"].append(
                {
                    "expected": expected,
                    **asdict(result),
                    "audio_sha256": hashlib.sha256(data).hexdigest(),
                    "inference_seconds": round(time.perf_counter() - started, 4),
                }
            )
        # All upload decoding workspaces are gone on success and failure.
        if list(directory.glob("voice-audio-*")):
            raise RuntimeError("Temporary audio files were not cleaned up")
        output["audio_temporary_files_cleaned"] = True
        output["ffmpeg_version"] = (
            subprocess.run(
                ["ffmpeg", "-version"], check=True, capture_output=True, timeout=5
            )
            .stdout.decode()
            .splitlines()[0]
        )
    return output


@app.local_entrypoint()
def main():
    # No synthesis, download or GPU allocation. Verify existing fixture bytes.
    root = BACKEND.parent / ".cache/r2-03c"
    fixtures = json.loads((root / "fixture-manifest.json").read_text())["manifest"]
    audios = {}
    for language in ("en", "zh", "ms", "ta", "bn", "tl", "id"):
        case_id = "c_" + language + "_symptom"
        entry = next(item for item in fixtures if item["id"] == case_id)
        data = (root / "audio" / (case_id + ".wav")).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError("Existing fixture changed")
        audios[language] = data
    result = smoke.remote(audios)
    output = BACKEND.parent / ".cache/r2-04"
    output.mkdir(exist_ok=True)
    (output / "cpu-smoke.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
