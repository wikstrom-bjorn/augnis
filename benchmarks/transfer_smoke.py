"""Development-only mechanism-transfer smoke run. From repo root:

python -m benchmarks.transfer_smoke --model qwen3.5:2b --output /path/to/new-run
"""

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
from statistics import mean
from urllib.request import build_opener, ProxyHandler, Request

from .forecast_contract import FORECAST_INSTRUCTION, parse_forecast

ARMS = ("facts", "correct_mapping", "wrong_mapping")
SOURCE = (
    "Source cases: In a bakery, two items bake simultaneously and the order ships "
    "when both are ready. In a weaving shop, dyeing finishes before weaving "
    "starts and the order ships after weaving."
)


@dataclass(frozen=True)
class Case:
    id: str
    family: str
    facts: str
    question: str
    first: int
    second: int
    new_first: int

    @property
    def outcome(self) -> bool:
        finish = max if self.family == "parallel" else lambda a, b: a + b
        return finish(self.new_first, self.second) < finish(self.first, self.second)


def dev_cases() -> tuple[Case, ...]:
    cases = (
        ("permits", "parallel", "permit reviews", 4, 8, 2),
        ("build", "parallel", "build checks", 9, 6, 3),
        ("archive", "sequence", "archive stages", 4, 8, 2),
        ("mosaic", "sequence", "mosaic stages", 5, 6, 5),
    )
    result = []
    for id_, family, domain, first, second, new_first in cases:
        topology = (
            "A and B start at the same time and completion requires both to finish."
            if family == "parallel"
            else "B starts immediately after A finishes, and the project completes when B finishes."
        )
        facts = (
            f"Target: two {domain}, A and B. {topology} "
            f"Originally A takes {first} hours and B takes {second} hours. "
            f"Under the proposed change A takes {new_first} hours; B is unchanged. "
            "Assume no other delays."
        )
        result.append(Case(id_, family, facts, "Will the change make the project finish earlier?", first, second, new_first))
    return tuple(result)


def prompt_for(case: Case, arm: str) -> str:
    if arm not in ARMS:
        raise ValueError(f"unknown arm: {arm}")
    source = "bakery" if case.family == "parallel" else "weaving shop"
    if arm == "wrong_mapping":
        source = "weaving shop" if source == "bakery" else "bakery"
    mapping = (
        "No candidate mapping supplied."
        if arm == "facts"
        else f"Candidate mapping: target A and B correspond to the first and second steps in the {source}."
    )
    return (
        f"{SOURCE}\n\n{case.facts}\n\n{mapping}\n"
        "Treat candidate mappings as hypotheses; prefer the stated facts if they conflict.\n\n"
        f"{case.question}\n{FORECAST_INSTRUCTION}"
    )


def _json(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True)


def run(output, cases, generate, settings, *, prompt_builder=prompt_for, study="transfer-smoke-development-v1"):
    cases = tuple(cases)
    if not cases or len({case.id for case in cases}) != len(cases):
        raise ValueError("a nonempty set of unique cases is required")
    output.mkdir(parents=True, exist_ok=False)
    cases_data = [dict(asdict(case), outcome=case.outcome) for case in cases]
    seed = settings.get("order_seed", 17)
    start = datetime.now(timezone.utc).isoformat()
    (output / "manifest.json").write_text(_json({
        "study": study, "started_at": start,
        "settings": settings, "order_seed": seed, "arms": ARMS,
        "cases": cases_data, "cases_sha256": hashlib.sha256(_json(cases_data).encode()).hexdigest(),
    }) + "\n", encoding="utf-8")
    rng = random.Random(seed)
    observations = {}
    with (output / "attempts.jsonl").open("x", encoding="utf-8", buffering=1) as log:
        for case in cases:
            arms = list(ARMS)
            rng.shuffle(arms)
            for arm in arms:
                prompt = prompt_builder(case, arm)
                attempted_at = datetime.now(timezone.utc).isoformat()
                response, probability, error = None, None, None
                try:
                    response = generate(prompt)
                except (OSError, ValueError, RuntimeError) as exc:
                    error = f"{type(exc).__name__}: {exc}"
                if response is not None:
                    probability = parse_forecast(response)
                status = "provider_error" if error else "parse_error" if probability is None else "valid"
                log.write(_json({
                    "case_id": case.id, "family": case.family, "outcome": case.outcome,
                    "arm": arm, "attempted_at": attempted_at, "prompt": prompt,
                    "raw_response": response, "status": status, "probability": probability,
                    "error": error,
                }) + "\n")
                observations[case.id, arm] = probability
    complete = [case for case in cases if all(observations[case.id, arm] is not None for arm in ARMS)]
    summary = {
        "cases": len(cases), "complete_cases": len(complete),
        "constant_50_matched_brier": 0.25 if complete else None,
        "arms": {
            arm: {
                "attempted": len(cases),
                "valid": sum(observations[case.id, arm] is not None for case in cases),
                "matched_brier": mean((observations[case.id, arm] - case.outcome) ** 2 for case in complete) if complete else None,
            } for arm in ARMS
        },
    }
    (output / "summary.json").write_text(_json(summary) + "\n", encoding="utf-8")
    return summary


def ollama_provider(model_tag, port):
    base = f"http://127.0.0.1:{port}"
    opener = build_opener(ProxyHandler({}))

    def request(path, payload=None):
        req = Request(base + path, data=None if payload is None else _json(payload).encode(),
                      headers={"Content-Type": "application/json"})
        with opener.open(req, timeout=120) as response:
            return json.load(response)

    models = request("/api/tags")["models"]
    model = next((item for item in models if item["name"] == model_tag), None)
    if not model or not model.get("digest"):
        raise ValueError("model tag with digest not found in local Ollama; no download attempted")
    payload = {
        "model": model_tag, "stream": False, "think": False,
        "format": {"type": "object", "properties": {"probability": {
            "type": "number", "minimum": 0, "maximum": 1,
        }}, "required": ["probability"], "additionalProperties": False},
        "options": {"temperature": 0, "seed": 17, "num_predict": 64},
    }

    def generate(prompt):
        result = request("/api/generate", dict(payload, prompt=prompt))
        if not isinstance(result.get("response"), str):
            raise ValueError("Ollama did not return a response string")
        return result["response"]

    metadata = dict(payload, model_digest=model["digest"], ollama_version=request("/api/version")["version"])
    return generate, metadata


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--model", required=True, help="exact installed Ollama model tag")
    cli.add_argument("--output", type=Path, required=True, help="directory that must not exist")
    cli.add_argument("--port", type=int, default=11434)
    args = cli.parse_args()
    generate, metadata = ollama_provider(args.model, args.port)
    summary = run(args.output, dev_cases(), generate, metadata)
    print(json.dumps(summary, indent=2))
    return 0 if summary["complete_cases"] == summary["cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
