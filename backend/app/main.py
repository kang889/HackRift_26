"""Minimal local API entrypoint."""

from fastapi import FastAPI

app = FastAPI(title="Voice Survey API")


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the API process is responding."""
    return {"status": "ok"}
