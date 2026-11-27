import numpy as np
import pytest

from analysis.calculations import ADC_LSB, buck, calibration, divider, telemetry, tolerance


def test_nominal_manual_cross_check():
    result = buck(12, 2)
    assert result["nonideal_duty"] == pytest.approx(0.433, abs=0.001)
    assert result["terminal_v"] == pytest.approx(4.9761, abs=0.0001)
    assert result["inductor_ripple_a"] == pytest.approx(0.896, abs=0.005)
    assert result["loss_w"] == pytest.approx(1.016, abs=0.025)


@pytest.mark.parametrize(
    "vin,load", [(0, 1), (12, 0), (17, 1), (12, 2.01), (float("nan"), 1), (12, float("inf"))]
)
def test_invalid_ccm(vin, load):
    with pytest.raises(ValueError):
        buck(vin, load)


def test_current_budget_and_adc():
    assert ADC_LSB == 0.000125
    result = telemetry()
    assert result["current_min_a_for_2pct"] == pytest.approx(0.10729, abs=0.0001)
    assert result["frame_budget_ms"] == pytest.approx(7.968, abs=0.01)


def test_divider():
    result = divider(16, 53_600, 10_000, 10e-9)
    assert result["adc_volts"] == pytest.approx(2.5157, abs=0.0001)
    assert result["source_ohm"] == pytest.approx(8427.67, rel=1e-4)
    assert result["adc_lsb_input_v"] == pytest.approx(0.000795)


def test_calibration_and_degenerate_pairs():
    assert calibration(np.array([1, 3, 5]), np.array([0, 1, 2])) == pytest.approx((2, 1))
    with pytest.raises(ValueError):
        calibration(np.array([1, 2]), np.array([1, 1]))
    with pytest.raises(ValueError):
        calibration(np.array([1]), np.array([1, 2]))


def test_tolerance_seed_and_bounds():
    a, series = tolerance(count=1024)
    b, _ = tolerance(count=1024)
    assert a == b
    low, high = a["terminal_worst_v"]
    assert low < np.min(series["terminal_v"]) < np.max(series["terminal_v"]) < high
    assert a["results"]["terminal_v"]["sensitivity_spearman"]["reference"] > 0.9
