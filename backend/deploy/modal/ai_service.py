"""R2-07 standalone internal AI service on Modal (workspace kang889, env main).

Two independently scaled components, both scale-to-zero:

* gateway  — authenticated FastAPI (CPU): audio preprocessing, SpeechBrain LID,
             Azure translation and TTS, readiness; validates everything before
             any GPU work and never starts the GPU for CPU capabilities.
* GpuWorker — one NVIDIA L4 (4 CPU, 16 GiB): Whisper Large V3 FP16 and Qwen3-4B
             Q8 resident together, loaded once per container from the existing
             verified /models cache. No downloads.

Not R1's public API: no persistence, sessions, confirmation or progression.
Deploy from backend/:  uv run modal deploy deploy/modal/ai_service.py
"""

from pathlib import Path

import modal

from modal_app import runtime_image, weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
# Asia-Pacific: beside R1 and Supabase (Singapore) and Azure (Japan East). Modal
# fixes a routing region at a function's first deploy, hence the new app name;
# the old us-east `voice-ai-service` app is stopped after cut-over.
APP_NAME = "voice-ai-service-ap"
SOURCES = ("app", "benchmarks", "model_runtime", "modal_app")
# Nearest Modal ingress to Singapore (there is no Singapore routing region).
ROUTING_REGION = "ap-south"
app = modal.App(APP_NAME)

translator_secret = modal.Secret.from_name(
    "azure-translator",
    required_keys=["TRANSLATOR_KEY", "TRANSLATOR_REGION", "TRANSLATOR_ENDPOINT"],
)
speech_secret = modal.Secret.from_name(
    "azure-speech", required_keys=["SPEECH_KEY", "SPEECH_REGION"]
)
auth_secret = modal.Secret.from_name(
    "voice-ai-service-auth", required_keys=["AI_SERVICE_TOKEN"]
)

# Existing pinned runtime + hash-locked FastAPI layer (constrained to the same
# shared versions as the model lock). Same image family as the R2-04 CPU check.
gateway_image = (
    runtime_image.pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-service.lock",
        extra_options="--require-hashes",
    )
    .add_local_python_source(*SOURCES)
    .add_local_file(BACKEND / "model_runtime/model-pins.json", "/opt/model-pins.json")
)
# Identical to the successful R2-05 L4 image (Whisper lock + CUDA library path).
gpu_image = (
    runtime_image.pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-whisper.lock",
        extra_options="--require-hashes",
    )
    .env(
        {
            "LD_LIBRARY_PATH": (
                "/usr/local/lib/python3.11/site-packages/nvidia/cublas/lib:"
                "/usr/local/lib/python3.11/site-packages/nvidia/cudnn/lib:"
                "/usr/local/nvidia/lib64:/usr/local/cuda/lib64"
            )
        }
    )
    .add_local_python_source(*SOURCES)
    .add_local_file(
        BACKEND / "benchmarks/r2_03b/modular-pins.json", "/opt/modular-pins.json"
    )
)


@app.cls(
    image=gpu_image,
    gpu="L4",
    cpu=4,
    memory=16384,
    volumes={"/models": weights},
    secrets=[translator_secret],
    # No region pin: "ap" L4 capacity was scarce (answers waited >120 s to be
    # scheduled). Any region costs ~0.2-0.4 s network per answer instead.
    routing_region=ROUTING_REGION,
    min_containers=0,
    max_containers=1,
    # Outlasts a full turn (confirm, listen, speak) so answers avoid a ~24 s
    # cold start; R1 also pings /v1/ready on patient activity.
    scaledown_window=300,
    timeout=150,
    startup_timeout=300,
    retries=0,
)
class GpuWorker:
    """One input at a time (no @modal.concurrent): the gateway returns 429 rather
    than queueing a second GPU request behind a running one."""

    @modal.enter()
    def load(self):
        # Input: none | Action: load Whisper+Qwen once | Output: resident runtime.
        from app.inference.runtime import CachedInferenceRuntime
        from app.service.backends import GpuInferenceLogic

        self.logic = GpuInferenceLogic(
            lambda: CachedInferenceRuntime(pins_path="/opt/modular-pins.json")
        )
        self.logic.start()  # Failure is recorded, not raised (no crash loop).

    @modal.method()
    def transcribe(self, audio, language):
        return self.logic.transcribe(audio, language)

    @modal.method()
    def interpret(self, english, question):
        return self.logic.interpret(english, question)

    @modal.method()
    def infer_answer(self, audio, session, question):
        return self.logic.infer_answer(audio, session, question)

    @modal.method()
    def ready(self):
        return self.logic.ready()

    @modal.exit()
    def unload(self):
        # Input: none | Action: terminate both model processes | Output: None.
        self.logic.close()


class RemoteGpu:
    """Gateway-side bridge: async Modal calls; cancellation propagates on deadline."""

    def __init__(self):
        self.worker = GpuWorker()

    async def _call(self, method, *args):
        from app.service.backends import unwrap

        return unwrap(await getattr(self.worker, method).remote.aio(*args))

    async def transcribe(self, audio, language):
        return await self._call("transcribe", audio, language)

    async def interpret(self, english, question):
        return await self._call("interpret", english, question)

    async def infer_answer(self, audio, session, question):
        return await self._call("infer_answer", audio, session, question)

    async def ready(self):
        return await self._call("ready")


@app.function(
    image=gateway_image,
    cpu=2.0,
    memory=4096,
    volumes={"/models": weights},
    secrets=[translator_secret, speech_secret, auth_secret],
    region="ap-southeast",  # Same area as R1, which calls it once per answer.
    routing_region=ROUTING_REGION,
    min_containers=0,
    max_containers=1,
    scaledown_window=300,  # Matches the GPU worker; avoids a ~6 s gateway restart.
    timeout=150,
    # No `retries`: Modal web functions never auto-retry (and reject the option).
)
@modal.concurrent(max_inputs=16)
@modal.asgi_app(label=APP_NAME)
def gateway():
    """Input: none | Action: build the authenticated app | Output: ASGI app."""
    import tempfile

    from app.language_id import SpeechBrainCPUClassifier
    from app.service.api import ServiceSettings, create_app
    from app.service.backends import CpuBackends

    work_dir = Path(tempfile.gettempdir()) / "voice-ai-voxlingua107"
    backends = CpuBackends(
        gpu=RemoteGpu(),
        classifier_factory=lambda: SpeechBrainCPUClassifier.from_cache(
            "/models", pins_path="/opt/model-pins.json", work_dir=work_dir
        ),
    )
    return create_app(backends, ServiceSettings.from_env())
