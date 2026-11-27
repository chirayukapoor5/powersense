"""Regression checks against the checked-in, reproducible engineering snapshot."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

EVIDENCE = Path(__file__).resolve().parents[1] / "verification/evidence"


def test_nominal_ripple_witness():
    folder = EVIDENCE / "spice/nominal"
    wave = np.genfromtxt(folder / "ripple-window.csv", delimiter=",", names=True)
    assert len(wave) > 1200
    assert np.isfinite(wave["output_v"]).all()
    assert np.all(np.diff(wave["seconds"]) >= 0)
    assert 4.9 < wave["output_v"].mean() < 5.1
    assert np.ptp(wave["output_v"]) == pytest.approx(0.0103, abs=0.0016)


def test_model_digest_and_corner_scope():
    metrics = json.loads((EVIDENCE / "metrics.json").read_text(encoding="utf-8"))
    assert len(metrics) == 21
    for row in metrics:
        path = EVIDENCE / "spice" / row["name"] / "buck.cir"
        normalized_input = path.read_text(encoding="utf-8").encode()
        assert hashlib.sha256(normalized_input).hexdigest() == row["model_digest_sha256"]
        assert row["max_step_ns"] <= 20.1
    step = next(row for row in metrics if row["name"] == "load-step")
    assert 4.5 < step["step_min_v"] < 4.7


def test_release_manifest_and_replay():
    manifest = json.loads((EVIDENCE / "manifest.json").read_text(encoding="utf-8"))
    scoped = {row["requirement_id"]: row for row in manifest}
    assert scoped["PWR-03"]["category"] == "BEHAVIOURAL SIMULATION"
    assert scoped["SNS-02"]["status"] == "FAIL"
    assert scoped["DIA-04"]["status"] == "BLOCKED"
    with (EVIDENCE / "replay-overload-actual.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    first_fault = next(row for row in rows if row["state"] == "FAULT")
    assert first_fault["ms"] == "70"
    assert first_fault["latched"] == "8"
    assert rows[-1]["state"] == "SAFE"
