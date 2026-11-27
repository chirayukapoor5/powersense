"""Measure end-to-end host CSV replay throughput without an embedded timing claim."""

import argparse
import json
from pathlib import Path
from statistics import median
import subprocess
from time import perf_counter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("executable", type=Path)
    parser.add_argument("--tool-label", required=True)
    parser.add_argument("--output", default=Path("verification/evidence/host-throughput.json"), type=Path)
    args = parser.parse_args()
    count = 10_000
    data = "".join(f"{index * 10},12,5,1.6,.72,32,0,0\n" for index in range(count))
    times = []
    for _ in range(5):
        start = perf_counter()
        subprocess.run(
            [str(args.executable.resolve())],
            input=data,
            text=True,
            stdout=subprocess.DEVNULL,
            timeout=20,
            check=True,
        )
        times.append(perf_counter() - start)
    evidence = {
        "category": "SOFTWARE-IN-THE-LOOP",
        "tool": args.tool_label,
        "frames_per_run": count,
        "repeats": len(times),
        "elapsed_s": times,
        "median_frames_per_second": int(count / median(times)),
        "command": "python scripts/benchmark_host.py <release-executable> --tool-label <local-toolchain>",
        "scope": "Host process start, CSV parsing, diagnostic update and serialization. "
        "Excludes real I2C transactions and target deadlines.",
    }
    args.output.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
