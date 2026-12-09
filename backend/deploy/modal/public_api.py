"""CPU-only questionnaire/session API; reuses the existing external AI service.

Run from backend/: uv run modal deploy deploy/modal/public_api.py -e main
Requires the migrated Supabase database and two existing/configured Modal secrets.
This application never mounts weights or declares a GPU.
"""

from pathlib import Path

import modal

from app.service.client import DEFAULT_URL

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-api")
image = (
    modal.Image.debian_slim(python_version="3.13")
    .pip_install_from_requirements(
        BACKEND / "deploy/modal/requirements-api.lock",
        extra_options="--require-hashes",
    )
    .env(
        {
            "DEMO_MODE": "0",
            "ALLOW_NO_PROXY_SECRET": "0",
            "SURVEY_DB": "",
            "AI_SERVICE_URL": DEFAULT_URL,
        }
    )
    .add_local_python_source("app")
    .add_local_file(BACKEND / "config/survey.json", "/root/config/survey.json")
)


@app.function(
    image=image,
    cpu=0.5,
    memory=512,
    min_containers=0,
    max_containers=1,
    scaledown_window=300,  # Keeps the session API and its DB/AI connections warm.
    timeout=200,
    secrets=[
        modal.Secret.from_name(
            "voice-ai-service-auth", required_keys=["AI_SERVICE_TOKEN"]
        ),
        modal.Secret.from_name(
            "voice-survey-api-config",
            required_keys=["BACKEND_SHARED_SECRET", "SUPABASE_DB_URL"],
        ),
    ],
)
@modal.concurrent(max_inputs=8)
@modal.asgi_app(label="voice-survey-api")
def api():
    from app.cloud import validate_cloud_environment

    validate_cloud_environment()
    from app.main import app as application

    return application
