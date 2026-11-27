# Laboratory evaluation guide

**PHYSICAL LAB MEASUREMENT — NOT EXECUTED.** Use a supervised current-limited low-voltage DC setup. Conduct bench work only after the PCB, part selection and ERC/DRC issues have been reviewed.

## Equipment and wiring

Use an isolated 0–20 V bench supply with adjustable current limit, DMMs for simultaneous voltage and current, electronic load with step capability, oscilloscope with 20 MHz limit and ground spring, calibrated temperature reference and a thermocouple. Record model, range, calibration date and accuracy for each instrument.

```text
DC supply +  ── J1+ → fuse → diode → TP1 → buck → TP3 / J2+ ── electronic load +
DC supply −  ── J1− ─────────────── TP6 / GND ─────── J2− ── electronic load −
Probe tips → TP1, TP2 or TP3, short ground to a nearby ground point
Temperature reference → next to U6 package, away from SW
```

An earth-referenced scope ground clips to board GND only. Use a suitable differential probe for shunt measurements or points with high common mode. Use an additional local ground pad beside each high-speed probe where possible.

## Sequence

1. Disconnect supply and load. Inspect orientation, solder joints, exposed pad and shorts. Use continuity at J1, TP1, TP3 and TP4, and measure resistance to TP6. Raise discrepancies before applying power.
2. Leave JP1 open. Set protected-plane input near the low end of 9–16 V after accounting for the diode drop. Start with a current limit near 100 mA and no load. Confirm polarity and housekeeping near 3.3 V, check I²C addresses and monitor for a rising current.
3. Close JP1 without changing wiring. Check startup, then add load in small steps to 2 A while staying inside the source, wiring and connector ratings. The maximum tested source setting must keep TP1 at or below 16 V. Document actual current limit and input drop.
4. Take DMM regulation readings at 9, 12 and 16 V protected input, with 0, 0.25, 1 and 2 A load. Compare terminal voltage to 4.90–5.10 V. Record loads as measured.
5. Measure ripple at TP3 with short ground, AC coupling and 20 MHz limit at 12 V / 2 A. Record probe attenuation, sample rate, acquisition window and load. Touch probe tip to ground locally to estimate noise floor. Repeat with a bandwidth change to identify instrument or probe artefacts.
6. Trigger from the electronic load and apply a 0.25-to-2 A step. Record actual edge rate, overshoot, undershoot and time to remain within ±2% of nominal. Begin with slow steps and observe if the supply current limit activates.
7. Compare telemetry against DMM readings. Use two nonclipping calibration points and take at least three independent holdout points. At 0.1 A include meter burden, ADC offset and repeat sweeps. Use ≥0.1 A for the ±2% criterion under review.
8. Capture simultaneously averaged TP1 voltage/current and TP3 voltage/current. Compute efficiency as Pout/Pin for the protected plane, and separately record jack power. Use environmental equilibration and include instrument uncertainty.
9. Compare TMP117 to the adjacent reference with the load stable. Record temperature rise, airflow, location and the time to settle. Board temperature and inferred junction temperature require different measurements and uncertainty.
10. Open JP1 while maintaining TP1 and verify 3.3 V and communication. Disconnect input after work. If current increases unexpectedly, a device overheats, or output exceeds the permitted range, turn off the supply output immediately and remove power before inspection.

| Case | Conditions | Acceptance | Observed |
| --- | --- | --- | --- |
| DC corners | TP1 9/12/16 V by load | TP3 4.90–5.10 V | — |
| Ripple | 12 V, 2 A, 20 MHz | <50 mVpp | — |
| Efficiency | 12 V, 2 A | >85% protected plane | — |
| Voltage / current calibration | 0–50°C operating evaluation | ±1% V / ±2% A in stated ranges | — |
| Mux cadence | Four channels | No missed 10 ms frames | — |
| Buck disable | TP1 maintained | Live V3V3 and telemetry | — |
