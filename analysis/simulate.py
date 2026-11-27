"""Run transparent ngspice scenarios and save source, logs, waveform extracts and metrics."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = {
    "VIN": "12",
    "LOAD": "2",
    "L": "8.2u",
    "C": "66u",
    "ESR": ".006",
    "RTOP": "100k",
    "OFFSET": "0",
    "GAINERR": "0",
    "EN": "1",
}
FIELDS = [
    "seconds",
    "input_v",
    "output_v",
    "load_a",
    "source_a",
    "inductor_a",
    "adc_input_v",
    "adc_output_v",
    "adc_load_v",
    "adc_source_v",
]
TEMPLATE = ROOT / "simulation/ngspice/buck.cir.in"


def run_one(name, config, exe, target, version):
    folder = target / name
    folder.mkdir(parents=True, exist_ok=True)
    settings = DEFAULTS | config
    source = re.sub(r"@([A-Z]+)@", lambda m: settings[m[1]], TEMPLATE.read_text())
    (folder / "buck.cir").write_text(source)
    wave_path = folder / "wave.dat"
    wave_path.unlink(missing_ok=True)
    command = [exe, "-b", "buck.cir"]
    result = subprocess.run(
        command, cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=180
    )
    (folder / "ngspice.log").write_text(result.stdout)
    if result.returncode or not wave_path.is_file() or "aborted" in result.stdout.lower():
        raise RuntimeError(f"{name}: see {folder / 'ngspice.log'}")
    wave = np.loadtxt(wave_path, skiprows=1)
    wave_path.unlink()
    t, vin, out, load, source_a, inductor = wave[:, :6].T
    if wave.shape[1] != len(FIELDS) or t[-1] < 0.01199 or not np.isfinite(wave).all():
        raise ValueError(f"{name}: incomplete waveform")
    steady = t >= 0.0115
    ts = t[steady]

    def mean(values):
        return float(np.trapezoid(values[steady], ts) / (ts[-1] - ts[0]))

    transient = (t >= 0.007) & (t <= 0.009)
    terminal = mean(out)
    sampled = np.concatenate((np.linspace(0, 0.012, 1201), np.linspace(0.01197, 0.012, 601)[:-1]))
    sampled.sort()
    compact = np.column_stack([sampled, *[np.interp(sampled, t, col) for col in wave[:, 1:].T]])
    with (folder / "waveform.csv").open("w", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(FIELDS)
        writer.writerows([[f"{v:.8g}" for v in row] for row in compact])
    exact_window = t >= 0.01197
    np.savetxt(
        folder / "ripple-window.csv",
        wave[exact_window, :],
        delimiter=",",
        header=",".join(FIELDS),
        comments="",
        fmt="%.9g",
    )
    return {
        "name": name,
        "configuration": settings,
        "command": "ngspice -b buck.cir",
        "model_digest_sha256": hashlib.sha256(source.encode()).hexdigest(),
        "tool_version": version,
        "raw_samples": len(t),
        "output_mean_v": terminal,
        "ripple_vpp": float(np.ptp(out[steady])),
        "input_power_w": mean(vin * source_a),
        "output_power_w": mean(out * load),
        "peak_inductor_a": float(np.max(inductor)),
        "step_min_v": float(np.min(out[transient])),
        "step_max_v": float(np.max(out[transient])),
        "startup_peak_v": float(np.max(out[t < 0.007])),
        "max_step_ns": float(np.max(np.diff(t)) * 1e9),
        "late_adc_load_v": float(wave[-1, 8]),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ngspice")
    parser.add_argument("--output", type=Path, default=ROOT / "build/simulation")
    parser.add_argument("--scenario", action="append")
    args = parser.parse_args()
    exe = args.ngspice or shutil.which("ngspice_con") or shutil.which("ngspice")
    if not exe:
        parser.error("ngspice missing; install it or set --ngspice")
    versions = subprocess.check_output([exe, "--version"], text=True)
    version = next(
        (line.strip("* ") for line in versions.splitlines() if "ngspice-" in line), versions.strip()
    )
    configs = json.loads((ROOT / "simulation/scenarios/scenarios.json").read_text())
    names = args.scenario or list(configs)
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(run_one, name, configs[name], exe, args.output, version) for name in names]
        results = []
        for future in futures:
            result = future.result()
            print(result["name"], f"{result['output_mean_v']:.4f} V", flush=True)
            results.append(result)
    (args.output / "metrics.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
