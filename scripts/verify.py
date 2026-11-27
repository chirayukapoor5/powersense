"""Run static checks, unit tests, ngspice, host replay, reports, KiCad and the production demo."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
PY = sys.executable
NPM = "npm.cmd" if os.name == "nt" else "npm"


def run(*command, cwd=ROOT):
    print("> " + subprocess.list2cmdline(map(str, command)), flush=True)
    subprocess.run([str(value) for value in command], cwd=cwd, check=True)


def firmware(cmake_generator=None):
    destination = BUILD / "firmware"
    args = ["-G", cmake_generator] if cmake_generator else []
    run("cmake", "-S", "firmware", "-B", destination, *args, "-DCMAKE_BUILD_TYPE=Release")
    run("cmake", "--build", destination, "--config", "Release")
    run(
        "ctest",
        "--test-dir",
        destination,
        "-C",
        "Release",
        "--output-on-failure",
        "--output-junit",
        BUILD / "ctest.xml",
    )
    name = "powersense_replay.exe" if os.name == "nt" else "powersense_replay"
    return next(path for path in [destination / "Release" / name, destination / name] if path.is_file())


def kicad(cli):
    evidence = ROOT / "verification/evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    if not cli:
        (BUILD / "kicad-status.json").write_text(
            json.dumps(
                {"status": "BLOCKED", "reason": "kicad-cli not on PATH. Install KiCad 10.0 or pass --kicad."}
            )
            + "\n"
        )
        print("KiCad checks BLOCKED (no CLI)", flush=True)
        return
    board = ROOT / "hardware/kicad/powersense.kicad_pcb"
    schematic = board.with_suffix(".kicad_sch")
    run(cli, "sch", "erc", "--format", "json", "-o", evidence / "erc.json", schematic)
    run(cli, "pcb", "drc", "--schematic-parity", "--format", "json", "-o", evidence / "drc.json", board)
    erc = json.loads((evidence / "erc.json").read_text(encoding="utf-8"))
    drc = json.loads((evidence / "drc.json").read_text(encoding="utf-8"))
    (BUILD / "kicad-status.json").write_text(
        json.dumps(
            {
                "status": "EXECUTED",
                "erc": sum(len(sheet["violations"]) for sheet in erc["sheets"]),
                "drc": len(drc["violations"]),
                "unconnected": len(drc["unconnected_items"]),
            },
            indent=2,
        )
        + "\n"
    )


def assets():
    docs = ROOT / "web/public/docs"
    docs.mkdir(parents=True, exist_ok=True)
    for name in ("laboratory-guide", "design-review", "quick-start", "customer-cases"):
        shutil.copyfile(ROOT / "docs" / (name + ".md"), docs / (name + ".md"))
    for source in (
        ROOT / "hardware/kicad/powersense-schematic.pdf",
        ROOT / "docs/application-note/powersense-application-note.pdf",
    ):
        name = "application-note.pdf" if "application" in source.name else source.name
        if source.is_file():
            shutil.copyfile(source, docs / name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "phase",
        nargs="?",
        default="verify",
        choices=["verify", "calculate", "simulate", "firmware-test", "report", "web-build"],
    )
    parser.add_argument("--ngspice")
    parser.add_argument("--kicad")
    parser.add_argument("--cmake-generator")
    parser.add_argument("--skip-browser", action="store_true")
    parser.add_argument(
        "--reuse-simulation",
        action="store_true",
        help="Retain previous simulator results. Full verification reruns SPICE by default.",
    )
    opts = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    if opts.phase in ["verify", "calculate"]:
        run(PY, "-m", "ruff", "check", "analysis", "scripts", "tests")
        run(PY, "-m", "ruff", "format", "--check", "analysis", "scripts", "tests")
        run(PY, "-m", "mypy", "-p", "analysis")
        run(
            PY,
            "-m",
            "pytest",
            "--junitxml",
            BUILD / "pytest.xml",
            "--cov=analysis.calculations",
            "--cov-fail-under=80",
        )
    if opts.phase in ["verify", "simulate"] and not opts.reuse_simulation:
        run(PY, "-m", "analysis.simulate", *(["--ngspice", opts.ngspice] if opts.ngspice else []))
    if opts.phase in ["verify", "firmware-test", "report"]:
        replay = firmware(opts.cmake_generator)
        if opts.phase != "firmware-test":
            run(PY, "-m", "analysis.evidence", "--replay", replay)
            kicad(opts.kicad or shutil.which("kicad-cli"))
            run(PY, "scripts/documents.py")
            run(PY, "scripts/presentation.py")
    if opts.phase in ["verify", "web-build"]:
        assets()
        run(NPM, "run", "lint", cwd=ROOT / "web")
        run(NPM, "test", cwd=ROOT / "web")
        run(NPM, "run", "build", cwd=ROOT / "web")
        if not opts.skip_browser:
            run(NPM, "run", "smoke", cwd=ROOT / "web")


if __name__ == "__main__":
    main()
