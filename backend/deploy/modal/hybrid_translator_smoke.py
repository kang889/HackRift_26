"""Required CPU-only Azure Translator connectivity and medical-text smoke test."""

import json
from pathlib import Path

import modal

app = modal.App("voice-survey-r2-03c-translator-smoke")
image = modal.Image.debian_slim(python_version="3.11").add_local_python_source(
    "benchmarks"
)


@app.function(
    image=image,
    gpu=None,
    cpu=0.125,
    memory=256,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=180,
    retries=0,
    secrets=[
        modal.Secret.from_name(
            "azure-translator",
            required_keys=[
                "TRANSLATOR_KEY",
                "TRANSLATOR_REGION",
                "TRANSLATOR_ENDPOINT",
            ],
        )
    ],
)
def smoke(cases):
    from benchmarks.r2_03c.translator import Translator, supported_languages

    supported = supported_languages()
    if not all(supported.values()):
        raise RuntimeError("A requested language is absent from Translator's live list")
    client = Translator()
    results = []
    for case in cases:
        result = {
            "id": case["id"],
            "language": case["language"],
            **client.translate(case["utterance"], case["language"]),
        }
        results.append(result)
        print(
            f"Translator smoke {case['id']}: HTTP {result['http_status']}", flush=True
        )
        if result.get("http_status") in (401, 403):
            break
    return {
        "supported_languages": supported,
        "cases": results,
        "credentials_returned": False,
        "api_version": "3.0",
    }


@app.local_entrypoint()
def main(diagnostic: bool = False):
    from benchmarks.r2_03.corpus import build_corpus
    from benchmarks.r2_03b.corpus import extra_cases

    root = Path.cwd().parent / ".cache/r2-03c"
    root.mkdir(parents=True, exist_ok=True)
    if diagnostic:
        result = diagnose.remote()
        (root / "translator-auth-diagnostic.json").write_text(
            json.dumps(result, indent=2)
        )
        print(json.dumps(result, indent=2))
        return
    cases = build_corpus()["cases"] + extra_cases()
    result = smoke.remote(cases)
    (root / "translator-smoke.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    failures = [
        x
        for x in result["cases"]
        if not x.get("output") or (x["language"] != "en" and x["http_status"] != 200)
    ]
    print(
        f"Saved {len(result['cases'])} actual smoke outputs; failures: {len(failures)}"
    )
    if failures or len(result["cases"]) != len(cases):
        raise RuntimeError(
            "Translator smoke connectivity failed; stop before GPU/model setup"
        )


@app.function(
    image=image,
    gpu=None,
    cpu=0.125,
    memory=256,
    min_containers=0,
    max_containers=1,
    scaledown_window=2,
    timeout=90,
    retries=0,
    secrets=[
        modal.Secret.from_name(
            "azure-translator",
            required_keys=[
                "TRANSLATOR_KEY",
                "TRANSLATOR_REGION",
                "TRANSLATOR_ENDPOINT",
            ],
        )
    ],
)
def diagnose():
    import os
    from urllib.parse import urlsplit

    from benchmarks.r2_03c.translator import Translator, clean_setting, endpoint_parts

    endpoint = clean_setting(os.environ["TRANSLATOR_ENDPOINT"])
    parsed = urlsplit(endpoint)
    client = Translator.__new__(Translator)
    client.key = clean_setting(os.environ["TRANSLATOR_KEY"])
    client.region = clean_setting(os.environ["TRANSLATOR_REGION"])
    try:
        client.host, client.path = endpoint_parts(endpoint)
        configured_valid = True
    except ValueError:
        configured_valid = False
    result = {
        "endpoint_is_https": parsed.scheme == "https",
        "endpoint_has_hostname": bool(parsed.hostname),
        "endpoint_has_query": bool(parsed.query),
        "endpoint_has_userinfo": bool(parsed.username or parsed.password),
        "endpoint_is_documented_format": configured_valid,
        "key_has_surrounding_quotes": len(client.key) > 1
        and client.key[0] == client.key[-1]
        and client.key[0] in "\"'",
        "probes": [],
    }
    for label in (
        "configured",
        "global_endpoint_with_region",
        "global_endpoint_without_region",
    ):
        if label == "configured" and not configured_valid:
            continue
        if label != "configured":
            client.host, client.path = (
                "api.cognitive.microsofttranslator.com",
                "/translate",
            )
        if label == "global_endpoint_without_region":
            client.region = "global"
        response = client.translate("我的膝盖疼。", "zh")
        result["probes"].append(
            {
                "configuration": label,
                "http_status": response.get("http_status"),
                "azure_error_code": response.get("azure_error_code"),
            }
        )
        if response.get("http_status") == 200:
            break
    return result
