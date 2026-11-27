"""Turn measured simulator output and native host replay into report and web data."""

import argparse
import csv
from datetime import datetime, timezone
from math import exp
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess

import matplotlib
import numpy as np

from analysis.calculations import DIV_IN, DIV_OUT, buck, calibration, telemetry, tolerance
from analysis.simulate import ROOT

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = ROOT / "verification/evidence"
PUBLIC = ROOT / "web/public/evidence"
BUILD = ROOT / "build/simulation"
HEADER = "ms,vin_v,vout_v,load_a,input_a,board_c,status,ack\n"
SIM = "BEHAVIOURAL SIMULATION"
SIL = "SOFTWARE-IN-THE-LOOP"


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def replay(name, records, executable, onset, expected, kind=SIL):
    src = OUT / f"replay-{name}.csv"
    src.write_text(HEADER + "".join(",".join(map(str, row)) + "\n" for row in records))
    result = subprocess.run(
        [executable], input=src.read_text(), capture_output=True, text=True, check=True, timeout=10
    )
    (OUT / f"replay-{name}-actual.csv").write_text(result.stdout)
    rows = list(csv.DictReader(result.stdout.splitlines()))
    states = [row["state"] for row in rows]
    events = [
        row
        for i, row in enumerate(rows)
        if i == 0 or (row["state"], row["latched"]) != (rows[i - 1]["state"], rows[i - 1]["latched"])
    ]
    detection = (
        next((int(row["ms"]) - onset for row in rows if int(row["latched"]) & expected == expected), None)
        if expected
        else None
    )
    passed = (
        (detection is not None and 0 <= detection < 100)
        if expected
        else all(int(row["latched"]) == 0 for row in rows)
    )
    if name == "warming":
        passed &= "WARNING" in states
    if name == "recovery":
        passed &= "RECOVERY" in states and states[-1] == "NORMAL"
    if name == "persistent":
        passed &= states[-1] == "SAFE" and int(rows[-1]["latched"]) == expected
    return {
        "name": name,
        "category": kind,
        "onset_ms": onset,
        "latency_ms": detection,
        "events": events,
        "passed": passed,
        "expected_mask": expected,
    }


def replays(executable):
    cases = {
        "brownout": (1, {1: 8.2}),
        "undervoltage": (2, {2: 4.4}),
        "overvoltage": (4, {2: 5.45}),
        "overload": (8, {3: 2.3}),
        "brief-spike": (0, {3: 2.8}),
        "warming": (16, {5: 83}),
        "stuck-reported": (512, {6: 512}),
        "adc-saturation": (128, {6: 128}),
        "link-failure": (1024, {6: 1024}),
        "i2c-failure": (64, {6: 64}),
        "noisy": (0, {}),
        "recovery": (2, {2: 4.4}),
        "persistent": (2, {2: 4.4}),
        "multiple": (10, {2: 4.4, 3: 2.3}),
        "threshold": (0, {2: 4.75, 3: 2.15}),
    }
    results = []
    for name, (expected, changes) in cases.items():
        records = []
        onset = 100 if name == "warming" else 50
        for ms in range(0, 201, 10):
            row = [ms, 12, 5, 1.6, 0.72, 32, 0, int(ms >= 130)]
            apply = ms >= 50 and (name != "brief-spike" or ms == 50)
            apply &= name != "recovery" or ms < 100
            if apply:
                for pos, value in changes.items():
                    row[pos] = value
            if name == "warming" and 50 <= ms < 100:
                row[5] = 70
            if name == "noisy" and ms >= 50:
                row[2] = 4.69 if ms % 20 else 5.03
            records.append(row)
        results.append(replay(name, records, executable, onset, expected))
    records = [[ms, 12, 5, 1, 0.45, 30, 0, 0] for ms in range(0, 50, 10)]
    records.extend([["tick", 75], ["tick", 85]])
    results.append(replay("missing", records, executable, 40, 32))
    for name, mask in [("nominal", 0), ("adc-clip", 128)]:
        with (BUILD / name / "waveform.csv").open() as stream:
            wave = list(csv.DictReader(stream))
        frames = []
        # Carry the simulated RC state into a 60 ms held-DC settling extension.
        metric = next(m for m in json.loads((BUILD / "metrics.json").read_text()) if m["name"] == name)
        for k, row in enumerate(wave[-40::3]):
            volts = [float(row[f"adc_{key}_v"]) for key in ("input", "output", "load", "source")]
            dc = [
                float(row["input_v"]) * DIV_IN,
                metric["output_mean_v"] * DIV_OUT,
                min(3.26, float(row["load_a"])),
                metric["input_power_w"] / float(row["input_v"]),
            ]
            decay = exp(-(60 + 10 * k) / 10)
            v = [
                round((final + (initial - final) * decay) / 0.000125) * 0.000125
                for initial, final in zip(volts, dc, strict=True)
            ]
            status = 128 if max(v[2:]) > 3 else 0
            frames.append([k * 10, v[0] / DIV_IN, v[1] / DIV_OUT, *v[2:], 30, status, 0])
        results.append(
            replay(
                f"spice-{name}",
                frames,
                executable,
                0,
                mask,
                f"{SIL} · {SIM} ADC proxies · analytical DC settling extension",
            )
        )
    return results


def plots(metrics, stats, arrays):
    def theme(ax):
        ax.grid(alpha=0.24)
        ax.spines[["top", "right"]].set_visible(False)

    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6), layout="constrained")
    for name in ("nominal", "load-step", "cap-low"):
        data = np.genfromtxt(BUILD / name / "waveform.csv", delimiter=",", names=True)
        axes[0].plot(data["seconds"] * 1e3, data["output_v"], label=name)
    axes[0].set(xlabel="Time (ms)", ylabel="Load terminal (V)", title="Startup and load step")
    axes[0].legend(frameon=False)
    data = np.genfromtxt(BUILD / "nominal/ripple-window.csv", delimiter=",", names=True)
    axes[1].plot(
        (data["seconds"] - 0.01197) * 1e6,
        (data["output_v"] - metrics[0]["output_mean_v"]) * 1000,
        color="#007f74",
    )
    axes[1].set(xlabel="Time from 11.97 ms (µs)", ylabel="Deviation (mV)", title="Switching ripple")
    for ax in axes:
        theme(ax)
    fig.savefig(OUT / "switching.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.5), layout="constrained")
    axes[0].hist(arrays["terminal_v"], bins=40, color="#0e756d")
    axes[0].axvline(4.9, color="#a74023", linestyle="--")
    axes[0].set(xlabel="Analytical loaded terminal (V)", ylabel="Sample count")
    ranks = stats["results"]["ripple_vpp"]["sensitivity_spearman"]
    keys = sorted(ranks, key=lambda k: abs(ranks[k]))[-5:]
    axes[1].barh(keys, [ranks[k] for k in keys], color="#0e756d")
    axes[1].set(xlabel="Spearman rank correlation", title="Ripple sensitivity")
    for ax in axes:
        theme(ax)
    fig.savefig(OUT / "tolerances.png", dpi=150)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path, required=True)
    args = parser.parse_args()
    for folder in (OUT, PUBLIC):
        folder.mkdir(parents=True, exist_ok=True)
    metrics = json.loads((BUILD / "metrics.json").read_text())
    nominal = next(m for m in metrics if m["name"] == "nominal")
    corners = [
        m
        for m in metrics
        if m["name"].startswith(("line-low", "line-high", "corner-"))
        or m["name"] in ("nominal", "load-one", "load-quarter", "no-load")
    ]
    v_min, v_max = min(m["output_mean_v"] for m in corners), max(m["output_mean_v"] for m in corners)
    study, arrays = tolerance()
    results = replays(args.replay.resolve())
    design, sense = buck(12, 2), telemetry()
    ref = np.array([0.1, 0.4, 1.0, 1.5, 2.0])
    raw = np.round((ref * 1.002 + 0.0008) / 0.000125) * 0.000125
    slope, offset = calibration(ref[[0, -1]], raw[[0, -1]])
    cal = {
        "category": "ANALYTICAL · synthetic calibration",
        "slope": slope,
        "offset": offset,
        "holdout_residual_ma": ((raw[1:-1] * slope + offset - ref[1:-1]) * 1000).tolist(),
    }
    firmware_ok = all(item["passed"] for item in results)
    release = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True)
    timestamp = datetime.now(timezone.utc).isoformat()
    hashes = hashlib.sha256()
    for path in sorted(
        list((ROOT / "analysis").glob("*.py"))
        + list((ROOT / "firmware").rglob("*.cpp"))
        + [
            ROOT / "firmware/include/powersense.hpp",
            ROOT / "simulation/scenarios/scenarios.json",
            ROOT / "simulation/ngspice/buck.cir.in",
        ]
    ):
        hashes.update(path.read_bytes())
    criteria = {
        "SP-01": (
            "PASS" if 4.9 <= v_min <= v_max <= 5.1 else "FAIL",
            SIM,
            f"{v_min:.5f}–{v_max:.5f} V; {len(corners)} forced-PWM corners",
            "metrics.json",
            "No PFM or TI controller",
        ),
        "SP-02": (
            "PASS" if nominal["ripple_vpp"] < 0.05 else "FAIL",
            SIM,
            f"{1000 * nominal['ripple_vpp']:.2f} mVpp",
            "metrics.json",
            "No parasitic spikes or probe transfer function",
        ),
        "AN-01": (
            "PASS" if design["efficiency"] > 0.85 else "FAIL",
            "ANALYTICAL",
            f"{100 * design['efficiency']:.2f}% protected plane estimate",
            "analytical.json",
            "Loss and thermal assumptions",
        ),
        "AN-02": (
            "PASS"
            if max(sense["voltage_worst_fraction_at_9v"], sense["voltage_worst_fraction_at_4_9v"]) < 0.01
            else "FAIL",
            "ANALYTICAL",
            f"Voltage {sense['voltage_worst_fraction_at_9v']:.3%}",
            "analytical.json",
            "Component budget excludes layout and bench error",
        ),
        "AN-04": (
            "PASS" if sense["current_worst_fraction_at_100ma"] < 0.02 else "FAIL",
            "ANALYTICAL",
            f"Current {sense['current_worst_fraction_at_100ma']:.3%} at 100 mA",
            "analytical.json",
            "Component budget excludes layout and bench error",
        ),
        "AN-03": (
            "PASS" if sense["frame_budget_ms"] <= 10 else "FAIL",
            "ANALYTICAL",
            f"{sense['frame_budget_ms']:.2f} ms frame budget",
            "analytical.json",
            "I2C target timing unverified",
        ),
        "FW-01": (
            "PASS" if firmware_ok else "FAIL",
            SIL,
            f"{sum(r['passed'] for r in results)}/{len(results)} replays met expectations",
            "replays.json",
            "Host timestamps; thermal conversion and bus timing excluded",
        ),
        "LAB-01": (
            "BLOCKED",
            "NOT VERIFIED",
            "Physical evaluation not executed",
            "",
            "Requires assembled board and instruments",
        ),
    }
    manifest = []
    with (ROOT / "verification/requirements.csv").open(encoding="utf-8") as stream:
        for req in csv.DictReader(stream):
            test = req["test"]
            status, category, actual, path, limitation = criteria[test]
            manifest.append(
                {
                    "requirement_id": req["id"],
                    "test_id": test,
                    "target": req["target"],
                    "expected": req["acceptance"],
                    "status": status,
                    "category": category,
                    "actual": actual,
                    "evidence": path,
                    "limitation": limitation,
                    "timestamp_utc": timestamp,
                    "git_commit": release.stdout.strip() or None,
                    "source_sha256": hashes.hexdigest(),
                    "tool_version": nominal["tool_version"]
                    if test.startswith("SP")
                    else (
                        "C++17 host replay"
                        if test.startswith("FW")
                        else ("NumPy " + np.__version__ if test.startswith("AN") else None)
                    ),
                    "model_version": nominal["model_digest_sha256"] if test.startswith("SP") else None,
                    "input_configuration": req["conditions"],
                    "seed": study["seed"] if test in ("AN-02", "AN-04") else None,
                    "command": "python scripts/verify.py" if status != "BLOCKED" else None,
                }
            )
    dump(OUT / "manifest.json", manifest)
    dump(OUT / "metrics.json", metrics)
    dump(
        OUT / "analytical.json", {"design": design, "sensing": sense, "tolerance": study, "calibration": cal}
    )
    dump(OUT / "replays.json", results)
    plots([nominal], study, arrays)
    for name in ("nominal", "load-step", "line-step", "cap-low", "esr-high", "shutdown", "no-load"):
        with (BUILD / name / "waveform.csv").open() as fp:
            rows = list(csv.DictReader(fp))
        dump(
            PUBLIC / f"{name}.json",
            [
                [float(r[k]) for k in ("seconds", "output_v", "load_a", "input_v", "adc_output_v")]
                for r in rows
            ],
        )
    (PUBLIC / "switching.png").write_bytes((OUT / "switching.png").read_bytes())
    (PUBLIC / "manifest.json").write_bytes((OUT / "manifest.json").read_bytes())
    report = [
        "# Requirements verification",
        "",
        "| ID | Test | Status | Evidence category | Actual |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in manifest:
        report.append("| {requirement_id} | {test_id} | {status} | {category} | {actual} |".format(**row))
    latencies = [r["latency_ms"] for r in results if r["latency_ms"] is not None and r["name"] != "missing"]
    report += [
        "",
        f"Median persistent-fault replay latency was {median(latencies):.0f} ms from the first observable frame.",
        "These results establish behaviour within the stated test scope. Physical validation is NOT EXECUTED.",
    ]
    (OUT.parent / "reports").mkdir(exist_ok=True)
    (OUT.parent / "reports/verification.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    dump(
        PUBLIC / "summary.json",
        {"metrics": metrics, "design": design, "sense": sense, "requirements": manifest, "replays": results},
    )
    if not firmware_ok:
        raise SystemExit("Firmware replay expectations failed. See replays.json.")


if __name__ == "__main__":
    main()
