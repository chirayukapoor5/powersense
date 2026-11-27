"""CCM design equations. SI units unless documented explicitly."""

from dataclasses import dataclass
from math import pi, sqrt

import numpy as np
from scipy.stats import spearmanr


@dataclass(frozen=True)
class Design:
    fs: float = 400_000
    inductance: float = 8.2e-6
    capacitance: float = 66e-6
    esr: float = 0.006
    winding: float = 0.035
    high_r: float = 0.075
    low_r: float = 0.050
    shunt: float = 0.020
    gain: float = 50
    top_fb: float = 100e3
    bottom_fb: float = 24.9e3
    reference: float = 1.0
    saturation: float = 4.0


DESIGN = Design()
ADC_LSB = 4.096 / 32768
DIV_IN = 10 / 63.6
DIV_OUT = 12.1 / 27.1


def buck(vin: float, load: float, d: Design = DESIGN) -> dict[str, float]:
    if not (9 <= vin <= 16 and 0.6 <= load <= 2):
        raise ValueError("CCM calculator supports 9–16 V and 0.6–2 A")
    rail = d.reference * (1 + d.top_fb / d.bottom_fb)
    ideal = rail / vin
    duty = (rail + load * (d.winding + d.low_r)) / (vin - load * (d.high_r - d.low_r))
    ripple = (rail + load * (d.winding + d.low_r)) * (1 - duty) / (d.inductance * d.fs)
    peak = load + ripple / 2
    mean_square = load**2 + ripple**2 / 12
    fet = mean_square * (d.high_r * duty + d.low_r * (1 - duty))
    winding = mean_square * d.winding
    switching = 0.5 * vin * load * 20e-9 * d.fs
    shunt = load**2 * d.shunt
    housekeeping = vin * 0.025
    other = 0.15  # Assumption for core, dead time, drive and controller combined.
    losses = fet + winding + switching + shunt + housekeeping + other
    terminal = rail - load * d.shunt
    watts = terminal * load
    return {
        "ideal_duty": ideal,
        "nonideal_duty": duty,
        "inductor_ripple_a": ripple,
        "peak_a": peak,
        "saturation_margin_a": d.saturation - peak,
        "input_cap_rms_a": load * sqrt(duty * (1 - duty)),
        "input_min_f_200mv": load * duty * (1 - duty) / (d.fs * 0.2),
        "output_min_f_25mv": ripple / (8 * d.fs * 0.025),
        "ripple_vpp": ripple * (d.esr + 1 / (8 * d.fs * d.capacitance)),
        "rail_v": rail,
        "terminal_v": terminal,
        "load_drop_v": load * d.shunt,
        "fet_w": fet,
        "switching_w": switching,
        "inductor_copper_w": winding,
        "shunt_w": shunt,
        "housekeeping_w": housekeeping,
        "other_w": other,
        "catch_diode_w": 0.0,
        "loss_w": losses,
        "efficiency": watts / (watts + losses),
        "buck_junction_c": 23 + 48 * (fet + switching + other),
        "ldo_junction_c": 23 + 70 * (vin - 3.3) * 0.025,
    }


def divider(v: float, top: float, bottom: float, c: float) -> dict[str, float]:
    ratio = bottom / (top + bottom)
    impedance = top * ratio
    return {
        "adc_volts": v * ratio,
        "divider_w": v**2 / (top + bottom),
        "source_ohm": impedance,
        "pole_hz": 1 / (2 * pi * impedance * c),
        "adc_lsb_input_v": ADC_LSB / ratio,
        "full_scale_input_v": 3.27 / ratio,
    }


def calibration(reference: np.ndarray, raw: np.ndarray) -> tuple[float, float]:
    if reference.size != raw.size or raw.size < 2 or np.ptp(raw) == 0:
        raise ValueError("Calibration requires paired points with nonzero raw span")
    slope, offset = np.polyfit(raw, reference, 1)
    return float(slope), float(offset)


def telemetry() -> dict[str, float]:
    # Single-ended ADC gain budget of 0.25% is a conservative design allowance.
    adc_error = 3 * ADC_LSB + ADC_LSB / 2
    current_additive = 50 * (15e-6 + 25 * 80e-9) + adc_error
    current_gain = 0.003 + 0.001 + 0.0025 + 25 * (10e-6 + 50e-6)
    return {
        "current_worst_fraction_at_100ma": current_gain + current_additive / 0.1,
        "current_min_a_for_2pct": current_additive / (0.02 - current_gain),
        "voltage_worst_fraction_at_9v": 0.002 + 0.0025 + (0.0016 + adc_error) / (9 * DIV_IN),
        "voltage_worst_fraction_at_4_9v": 0.002 + 0.0025 + (0.0016 + adc_error) / (4.9 * DIV_OUT),
        "adc_lsb_v": ADC_LSB,
        "current_lsb_a": ADC_LSB,
        "slot_budget_ms": 1000 / (860 * 0.9) + 0.45,
        "frame_budget_ms": 4 * (1000 / (860 * 0.9) + 0.45) + 1,
        "anti_alias_pole_hz": 1 / (2 * pi * 0.010),
    }


def tolerance(seed: int = 20261127, count: int = 4096):
    rng = np.random.default_rng(seed)
    names = [
        "reference",
        "feedback_top",
        "feedback_bottom",
        "capacitance",
        "esr",
        "inductance",
        "shunt",
        "sense_gain",
        "sense_offset",
        "switch_time",
        "winding",
        "thermal_resistance",
    ]
    x = rng.uniform(-1, 1, (count, len(names)))
    ref, top, bottom, cap, esr, inductance, shunt, gain, offset, edge, winding, theta = x.T
    vout = (1 + 0.01 * ref) * (1 + 100e3 * (1 + 0.001 * top) / (24.9e3 * (1 + 0.001 * bottom)))
    vout -= 2 * 0.02 * (1 + 0.001 * shunt)
    delta_i = 5 * (1 - 5 / 12) / (400e3 * 8.2e-6 * (1 + 0.2 * inductance))
    ripple = delta_i * (0.006 * (1 + 0.5 * esr) + 1 / (8 * 400e3 * 66e-6 * (1 + 0.3 * cap)))
    sense_error = ((1 + 0.001 * shunt) * (1 + 0.003 * gain) - 1) * 0.1 + 0.00075 * offset
    switch_w = 0.096 * (1 + 0.5 * edge)
    loss_w = buck(12, 2)["loss_w"] + switch_w - 0.096 + 0.14 * 0.25 * winding
    efficiency = 2 * vout / (2 * vout + loss_w)
    temperature = 23 + 48 * (1 + 0.35 * theta) * (0.24 + switch_w)
    outputs = {
        "terminal_v": vout,
        "ripple_vpp": ripple,
        "sense_error_a": sense_error,
        "efficiency": efficiency,
        "junction_c": temperature,
    }
    result = {}
    for key, values in outputs.items():
        rho = [float(spearmanr(x[:, idx], values).statistic) for idx in range(len(names))]
        result[key] = {
            "p025_median_p975": np.quantile(values, [0.025, 0.5, 0.975]).tolist(),
            "sensitivity_spearman": dict(zip(names, rho, strict=True)),
        }
    upper = 1.01 * (1 + 100.1 / 24.8751) - 0.040 * 0.999
    lower = 0.99 * (1 + 99.9 / 24.9249) - 0.040 * 1.001
    return {"seed": seed, "count": count, "results": result, "terminal_worst_v": [lower, upper]}, outputs
