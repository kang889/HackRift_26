"""Q4 rerun, 3B Q8 and 10B Q8, sequentially in one ephemeral L4 lifecycle."""

from pathlib import Path

import modal

from modal_app import image as existing_image
from modal_app import weights

BACKEND = Path(__file__).resolve().parents[2] if modal.is_local() else Path("/root")
app = modal.App("voice-survey-r2-03b-meralion")
image = existing_image.add_local_file(
    BACKEND / "benchmarks/r2_03b/model-pins.json", "/opt/comparison-pins.json"
).add_local_python_source("benchmarks")


@app.function(
    image=image,
    gpu="L4",
    cpu=4,
    memory=16384,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    volumes={"/models": weights},
    timeout=900,
    retries=0,
)
def compare(cases, audios):
    from benchmarks.r2_03b.runtime import meralion_comparison

    return meralion_comparison(cases, audios)


@app.local_entrypoint()
def main(budget_usd: float = 0):
    from benchmarks.r2_03b.local import run

    run(compare, budget_usd)
