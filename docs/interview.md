# PowerSense interview preparation

| # | Question | Answer |
| --- | --- | --- |
| 1 | What is the application? | A 5 V industrial sensor-node laboratory design with mixed-signal monitoring and customer troubleshooting. |
| 2 | What input voltage do you specify? | 9–16 V at TP1 after the fuse and series diode, with 12 V nominal. Jack voltage includes the protection drop. |
| 3 | Why a buck topology? | Vin is always above the required output under normal conditions, so a step-down stage has the needed conversion range. |
| 4 | What is the ideal duty cycle? | D ≈ Vout/Vin. For the 5.016 V pre-shunt rail at 12 V it is 41.8%. |
| 5 | Why is actual duty higher? | The switches and inductor winding drop voltage. The average-drop calculation gives about 43.4% at 2 A. |
| 6 | Why choose LMR33630ADDA? | It has a 400 kHz 5 V reference design, integrated synchronous switches and 3 A continuous rating. |
| 7 | What did TPS54331 offer? | Flexible external compensation and documentation, with a catch diode that adds heat and BOM cost. |
| 8 | Why decline the TPS54202 baseline? | Its 2 A rating leaves no nameplate current margin at the target. |
| 9 | How does inductor current ramp? | With vL/L. It rises during high-side conduction and falls through the low-side conduction path. |
| 10 | Calculate nominal ripple current. | 5.186 × (1 − .434)/(400000 × 8.2 µH) ≈ 0.896 A peak-to-peak. |
| 11 | Calculate the peak current. | 2 A + 0.896/2 ≈ 2.45 A, before transient and tolerance allowances. |
| 12 | What happens at saturation? | Differential inductance falls, increasing slope and peak current. Use the hot saturation curve and compare to current limit. |
| 13 | What sets the feedback output? | The 100 kΩ and 24.9 kΩ ratio multiplies the 1 V reference to around 5.016 V. |
| 14 | Why feedback before the shunt? | It avoids placing the shunt connector or load harness inside the compensation loop. At 2 A the load sees approximately 40 mV less. |
| 15 | What creates ripple? | Inductor ripple charges and discharges the capacitor bank. ESR converts ripple current into extra voltage variation, and layout adds spikes. |
| 16 | What is your simulated ripple? | 10.83 mVpp nominal from the generic high-bandwidth ngspice trace. |
| 17 | What is the analytical ripple estimate? | Approximately 9.6 mVpp using 66 µF effective capacitance and 6 mΩ ESR. |
| 18 | Why use effective capacitance? | MLCC capacitance can fall under DC bias and aging. The bank has 88 µF nameplate and 66 µF assumed effective. |
| 19 | What was the transient finding? | The idealized 0.25-to-2 A step dipped to around 4.57 V, despite valid steady-state means. |
| 20 | Can the simulation establish loop phase margin? | A generic PI power stage cannot characterize the device internal loop. Use vendor and bench loop evidence. |
| 21 | What is PFM? | Pulse-frequency modulation changes the effective switching cadence at light load. The forced-PWM generic fixture cannot establish PFM behaviour. |
| 22 | How do you calculate efficiency? | At steady state, mean output power divided by mean input power at declared test planes. The analytical protected-plane estimate is 90.74%. |
| 23 | What limits that efficiency estimate? | Assumed RDS(on), edge time, DCR, losses and housekeeping; jack protection and minor board losses are outside the estimate. |
| 24 | Why use independent housekeeping? | It can keep monitoring alive while JP1 disables conversion, provided TP1 still supplies adequate input. |
| 25 | Why high-side shunts? | Preserve the common ground reference for sensors and observe voltage drop on each rail. |
| 26 | Why a 20 mΩ shunt and INA190A2? | 50 V/V × 20 mΩ = 1 V/A, and the shunt dissipates 80 mW at 2 A. |
| 27 | When would INA240 be preferable? | With high common-mode slew or PWM rejection requirements. It has higher bandwidth and higher supply minimum. |
| 28 | What is common-mode voltage? | The average voltage at the two current-sense inputs relative to circuit ground. |
| 29 | Why Kelvin connections? | They help the amplifier see the shunt element voltage without load current drops from PCB traces. |
| 30 | What causes the 100 mA miss? | The additive offset and ADC term are large versus the 100 mV signal. The uncalibrated budget is 2.087%. |
| 31 | What can calibration remove? | Repeatable offset and gain. Residual drift, nonlinearity, reference error, noise and wiring uncertainty remain. |
| 32 | Why unity-gain TLV9062 stages? | They buffer the voltage dividers from dynamic ADC loading. A series resistor isolates the downstream 10 µF. |
| 33 | What is buffer input headroom? | At 16 V, divider voltage is about 2.516 V. At 5.10 V output, the divider produces about 2.277 V. |
| 34 | How much is an ADC code? | 4.096 V/32768 = 125 µV. With 1 V/A gain, 125 µA per code. |
| 35 | Can you use the entire ADC code span? | Single-ended measurements use nonnegative codes. The 3.3 V rail restricts pin headroom despite selecting ±4.096 V PGA. |
| 36 | Why 860 SPS for a 100 Hz frame? | Four MUX conversions share the conversion rate. With overhead and slow-rate variation the budget is about 7.97 ms per frame. |
| 37 | What is Nyquist here? | At 100 samples/s it is 50 Hz per channel. The analog 15.9 Hz pole reduces alias risk and 400 kHz is probed separately. |
| 38 | What does TMP117 measure? | Its own package temperature, influenced by placement and heat flow. Junction estimate is a separate model and test. |
| 39 | What is the difference between EWMA and moving average? | EWMA assigns exponential weights and needs one stored value. The five-point moving mean has an explicit finite window. |
| 40 | How does debounce affect latency? | Three frames 10 ms apart confirm at 20 ms from the first observable frame. Scheduling, filters and physical time add delay. |
| 41 | What does the watchdog do here? | The host tick supervises missing data. An embedded hardware watchdog and target reset verification remain open. |
| 42 | Can firmware shut down the rail? | JP1 defines hardware enable. Firmware reports a latched supervisory state. |
| 43 | How should ripple be probed? | Short ground spring, AC coupling, known scope bandwidth and recorded noise floor at TP3. |
| 44 | Where are the layout hotspots? | VIN-to-PGND input loop, SW and BOOT, shunt Kelvin traces, ground return and the thermal pad. |
| 45 | What is the first support question after a reset? | Which rail drops, how far, and for how long? Request synchronized TP1, TP3, TP4, current and reset. |
| 46 | What do ERC and DRC establish? | They check CAD connectivity and geometry against the selected rules. Physical operation, assembly and EMC require their own evidence. |
| 47 | How did you check the model source? | The release archives the expanded generic decks and records model hash, simulator version and scope. The TI model attempt is separately documented. |
| 48 | What would you finish next? | Verify the physical board, target acquisition cadence, component-specific protection and current-sense calibration residuals. |

## Two-minute explanation

Begin with a sensor node that resets when its load or source changes. Explain the 9–16 V-to-5 V problem and why a 400 kHz synchronous reference implementation was chosen. Follow power from TP1 through the buck and two shunts and explain the separate LDO. Use the 10.83 mVpp switching result and the load-step dip to illustrate how to read model evidence. Conclude with the current-sense miss, the C++ latch timeline and the hardware closure plan.

## Five-minute technical walkthrough

Spend the first minute on requirements and component trade-offs. Use minute two to derive duty and the 0.896 A ripple with a calculator. In minute three, derive 1 V/A and show why ADC timing and sensor error depend on range and sample budget. In minute four, compare the two SPICE timebases and replay an overload. In minute five, show evidence provenance, the PCB and the exact bench measurements needed to validate the open items.

## Ten-minute presentation script

1. **0:00–1:00** Introduce the customer reset complaint and ask what voltage, time and load define a failure.
2. **1:00–2:00** Walk through power, measurement and supervision domains, including JP1.
3. **2:00–3:00** Compare the three TI buck options and two current amplifiers.
4. **3:00–4:30** Derive 43.4% duty, 2.45 A peak, 40 mV shunt drop and 90.74% estimated efficiency.
5. **4:30–6:00** Compare the measured-in-model ripple and load-step plots. Explain the behavioral scope.
6. **6:00–7:00** Quantify the current error budget and distinguish simulation, synthetic calibration and physical calibration.
7. **7:00–8:00** Replay the overload and present the timestamped evidence.
8. **8:00–9:00** Discuss layout choices, instrument setup and one fictional customer case.
9. **9:00–10:00** Summarize evidence and each release prerequisite.

Practice writing `D = Vout/Vin`, `ΔI = Voff(1−D)/(Lfs)`, `Vshunt = IR`, and `LSB = FSR/32768` with quantities and units. Cross-check the outputs against the calculation workbook. Reproduce the nominal scope case with `python -m analysis.simulate --scenario nominal` using an isolated `--output` directory, then compare its metrics to the release evidence.
