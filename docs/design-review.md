# Design review

This independent, unmanufactured prototype uses the LMR33630DDA 400 kHz reference design and a separate 3.3 V telemetry path. [Component selection](component-selection.md) records candidate trade-offs and source revisions. [Architecture](architecture/system.md) shows the power and signal paths.

## Hand calculations

- Feedback rail = `1.000 × (1 + 100/24.9) = 5.016 V`. At 2 A, shunt voltage is `0.020 × 2 = 0.040 V`, giving 4.976 V at TP3 before PCB drops.
- Ideal duty = 5.016 / 12 = 41.8%. Average-drop duty = (5.016 + 2 × 0.085) / (12 − 2 × 0.025) = 43.4%. With 8.2 µH and 400 kHz, ripple ≈ 0.896 A and peak ≈ 2.45 A. A 4 A saturation target leaves ≈1.55 A at this point. Check saturation versus temperature and current limit before choosing a part.
- Ripple ≈ 0.896 × (0.006 + 1/(8 × 400000 × 0.000066)) ≈ 9.6 mVpp. ESL, layout spikes, PFM and measurement bandwidth can change the result. The four 22 µF parts contribute 66 µF effective by assumption.
- Loss terms are 0.247 W switch conduction, 0.096 W overlap switching, 0.142 W winding, 0.080 W shunt, 0.300 W housekeeping input and 0.150 W allowance. Total ≈ 1.016 W. 9.952/(9.952 + 1.016) ≈ 90.74%. TP1 excludes fuse and diode loss. Input shunt, PCB copper and connector loss are omissions from this simple loss estimate and require margin confirmation.
- At 16 V, input divider yields 2.516 V, while 5.1 V yields 2.277 V on the output divider. Divider source impedances are 8.43 kΩ and 6.70 kΩ. Their 10 nF capacitors give approximately 1.89 kHz and 2.38 kHz before each unity-gain follower.
- At the ADC, 1 kΩ × 10 µF yields τ = 10 ms, 15.9 Hz pole, about 46 ms to 1% of a step and 10.4 dB attenuation at 50 Hz. Values near Nyquist need additional verification. The calculation assumes effective capacitance and a linear unloaded RC. ADC input impedance creates gain error and must be measured with stated rate and mux sequence.
- Current sense 125 µV/code gives 0.125 mA/code. Ratio tolerance, offset, drift and acquisition allowances yield a 2.087% budget at 100 mA. The 2% limit crosses around 107 mA using the current uncalibrated model. Retain the failed 100 mA requirement while verifying calibration residuals and considering a two-range current channel.
- Input capacitance: at 12 V, 2 A and 43.4% duty, ripple current is 0.99 A RMS and ≈6.1 µF effective holds a 200 mV simple rectangular-charge model. Verify the selected 10 µF part retains that capacitance at 16 V or increase it. Budget startup energy and diode/inrush.
- The thermal example uses 23°C ambient, 48°C/W buck and 70°C/W LDO sensitivity assumptions. Operation near other heat sources needs thermocouple correlation. TMP117 tracks local package temperature.

## Analog implementation and operating limits

The input series resistor in each divider limits clamp current only if an external clamp is later implemented. Normal signal levels fit the TLV9062/ADS1115 rails. Output divider headroom ends near 7.3 V, input near 20.8 V. A stuck high-side switch, external connector overvoltage, power sequencing and MCU backfeed can violate ratings. This prototype purpose is a current-limited 9–16 V protected-plane lab design. Qualify input overvoltage and independent ADC protection before intentional physical fault tests.

Direct divider-to-ADC reduces current and component cost. Dynamic ADC input impedance would then load the ~7–8 kΩ dividers, degrading ratio accuracy and settling. The followers isolate these impedances. The downstream 1 kΩ resistor isolates the 10 µF load from each amplifier output and reduces transient current. Evaluate TLV9062 loop stability, crossover behaviour, saturation recovery, slew, output swing and rail sequencing in a dedicated vendor-model or bench test. The model uses clipped ideal followers and captures RC response only.

## Prototype review checklist

- [x] Read DDA pin functions and identify BOOT, VCC, FB, SW and EP.
- [x] Define independent housekeeping and jumper-owned enable.
- [x] Locate each stage, shunt, ADC and local temperature sensor in an editable PCB.
- [x] Complete routing, check each rail against the schematic and move sense taps directly to the shunt pads.
- [ ] Reduce the U1 CIN-to-PGND loop and validate gate-loop layout against TI reference. Keep SW copper small and away from sense and feedback.
- [ ] Confirm BOM part numbers, DC bias capacitance, fuse curve, pad geometry and paste apertures against assembly capability.
- [x] Resolve the reported ERC/DRC findings and compare schematic and board connectivity.
- [ ] Confirm probe access, physical shunt pickup and thermal copper on an assembled board.
- [ ] Complete load, ripple, loop stability, thermal and fault bench checks before release.

The FMEA uses illustrative 1–10 ratings. Severity runs from negligible telemetry disturbance to likely loss of the customer rail or damage. Occurrence runs from rare to frequent in the assumed prototype use. Detection runs from straightforward observation to a latent failure with limited diagnostic coverage. Each RPN is the product of those scores. Prioritize input and feedback faults by severity, then use the RPN to compare risks with similar consequences.

See [verified requirements](../verification/reports/verification.md), [FMEA](risk-register.csv), and [bench plan](laboratory-guide.md).
