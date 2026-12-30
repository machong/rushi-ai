"""Pair local R7 synthetic outputs without guessing answer quality."""
import argparse
import json
import math
from pathlib import Path
from statistics import median

from compare_local import evidence_cases, fingerprint, probes


def read_run(path, expected_model, suite=probes):
    expected = {key for key, _ in suite()}
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        key = row["case"]
        if key not in expected or key in rows or row["model"] != expected_model:
            raise ValueError(f"unexpected model, duplicate or unknown case: {key}")
        if not isinstance(row["answer"], str) or not row["answer"].strip():
            raise ValueError(f"empty answer: {key}")
        for field in ("seconds", "peak_mib"):
            x = row[field]
            if type(x) not in (float, int) or not math.isfinite(x) or x < 0:
                raise ValueError(f"invalid {field}: {key}")
        rows[key] = row
    if missing := expected - rows.keys():
        raise ValueError(f"missing: {sorted(missing)}")
    return rows


def check_inputs(runs, suite=probes):
    for key, messages in suite():
        if any(not run[key].get("rendered_sha256") for run in runs):
            raise ValueError(f"{key}: missing rendered digest")
        if any(run[key].get("input_sha256") != fingerprint(messages) for run in runs):
            raise ValueError(f"{key}: input mismatch or legacy result, rerun both models")
    return sum(runs[0][key].get("rendered_sha256") != runs[1][key].get("rendered_sha256")
                      for key in runs[0])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--evidence", action="store_true")
    args = parser.parse_args()
    suite = evidence_cases if args.evidence else probes
    runs = [read_run(args.baseline, "Qwen3-1.7B-4bit", suite),
            read_run(args.candidate, "Qwen3-4B-4bit", suite)]
    differences = check_inputs(runs, suite)
    print("different rendered prompts:", differences)
    for run in runs:
        print(next(iter(run.values()))["model"], "median seconds",
              median(r["seconds"] for r in run.values()), "peak MiB",
              max(r["peak_mib"] for r in run.values()))
    for key, messages in suite():
        print(key, messages[-1]["content"])
        for run in runs:
            print(run[key]["model"], run[key]["answer"])


if __name__ == "__main__":
    main()
