# Fictional applications-engineering cases

These are independently constructed investigations. They represent hypothetical customer reports; each evidence reference describes the executed scope.

## A · Unstable output during load changes

**Report and questions.** A node crosses its reset threshold when a sensor is activated. What is the actual current step, rise time, reset threshold, converter input during the event and fitted capacitor part number?

**Hypotheses and reproduction.** An abrupt 0.25-to-2 A step consumes output charge while inductor current and the loop respond. Run the `load-step` fixture and compare `cap-low`, `esr-high` and `inductor-low` steady results, then repeat the same transient with each value changed independently. Capture TP1, TP3, inductor current and reset.

**Evidence and finding.** The executed generic load step dips near 4.57 V. A short excursion is possible even when DC regulation and ripple pass. The staged sensitivity runs isolate parameter effects on nominal switching, and a matched-step sweep plus loop-gain measurement remains necessary. A resistive harness or input sag can look similar.

**Action and verification.** Confirm Ceff under bias, connector drops and loop response before substituting capacitors. Qualify stable load-step response at all input corners against the customer's actual reset threshold and tolerable duration.

**Reply.** Please send a triggered capture of load current, TP1 and TP3, plus the capacitor manufacturer and part number. The model reproduces a droop with a fast load step. These traces will help identify the contribution from the source and convert the reset symptom into a timing requirement.

## B · Current range disagreement

**Report and questions.** The device reads high against a meter at 100 mA. Was the meter in series? What are the exact shunt, wiring, operating temperature, ADC gain and calibration points?

**Hypotheses and reproduction.** Gain, shunt tolerance, Kelvin error, ADC offset, clipping and meter burden can contribute. Run `sense-offset`, inspect `analytical.json` and sweep a calibrated current source across 0.1–2 A with separately recorded raw codes.

**Evidence and finding.** The analytical worst-case stack is 2.087% at 100 mA. Offset contributes for a fixed voltage error while gain contributions scale with current. At high load the clipping fixture exercises the guarded range. The numerical calibration uses deterministic synthetic data and leaves physical residuals open.

**Action and verification.** Check wiring and analog output before fitting slope and offset. Use a reference with known uncertainty and independent holdout points at multiple temperatures. Qualify and document the minimum current meeting 2%.

**Reply.** The uncalibrated budget allows just over 2% at 100 mA. Please share the raw ADC codes and meter setup so we can check offset, wiring and headroom before fitting calibration.

## C · Housing temperature climbs at higher loads

**Report and questions.** The housing warms under high load. What are the load duty cycle, input voltage, PCB copper, case airflow and sensor location? Is software temperature compared with a local reference?

**Hypotheses and reproduction.** Switch conduction increases with RMS current. Magnetics, LDO and reverse diode add losses. Replay `warming` for state logic and inspect the loss breakdown and temperature assumptions in `analytical.json`. On the bench use simultaneous power readings and thermocouples near U1, U2, L1 and U6.

**Evidence and finding.** The analytical protected-plane estimate is about 1.02 W total losses at 12 V/2 A. The warning and fault are driven by fixture temperature. Junction thermal resistance and enclosure conditions are unresolved, and TMP117 sees local package temperature.

**Action and verification.** Prioritise exposed-pad copper and inductor choice. Include diode drop in the jack-level budget. Validate thermal equilibrium at 9, 12 and 16 V and the actual worst ambient.

**Reply.** Please provide power readings and the temperature probe locations. We can then compare dissipation to the model and identify which component is heating the assembly.

## D · Resets during input disturbance

**Report and questions.** A neighboring actuator causes resets. How low and for how long does TP1 fall? Does the MCU reset or only the 5 V customer load?

**Hypotheses and reproduction.** Cable drop, current limiting, protection drop, regulator dropout and firmware timeout are alternatives. The `line-step` deck applies a 12-to-9 V step above dropout. The `brownout` replay crosses the software threshold with synthetic input. Capture J1, TP1, TP3, TP4 and reset on one timebase.

**Evidence and finding.** The TI 5 V reference input range and the generic 9 V disturbance stay in a viable design range, while firmware detects a persistent 8.2 V report in host replay. Energy storage, minimum housekeeping headroom and real-source undervoltage are unverified.

**Action and verification.** Separate source cable from load return effects. Determine reset cause and compare brownout duration to required ride-through. Test JP1 off with input maintained and capture both supply domains.

**Reply.** Please share a single capture of protected input, both rails and reset. The 9 V model step gives a bounded baseline, and the actual event depth and duration will determine which path to investigate.

## E · Noisy sensor readings

**Report and questions.** Reported values wander under load. Are readings already averaged, is the PGA fixed and does the noise correlate with switching, I²C, or other equipment?

**Hypotheses and reproduction.** Aliasing, unstable analog drive, ADC source impedance, layout coupling or poor scope ground can all appear as noise. Replay `noisy`; compare raw sampled code time series to a short-ground high-bandwidth trace and an ADC-input trace.

**Evidence and finding.** The 15.9 Hz pole attenuates 50 Hz by about 10.4 dB. The replay rejects alternating short excursions under the three-frame rule. Noise spectra, line pickup and actual filter effective capacitance remain unknown.

**Action and verification.** Check source impedance, amplifier output isolation, ground continuity and effective capacitance. Profile raw codes with and without load, then vary sampling cadence to identify alias movement. Verify transient observability after any filtering change.

**Reply.** Please send the unfiltered code stream, its timestamps and a probe trace at the analog input. That lets us distinguish front-end noise from filtering and sampling effects.
