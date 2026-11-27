# Independent engineering audit

Audit perspective: skeptical independent review of the checked-in design and evidence. The audit uses the repository's CAD, equations, models and executable tests. Physical validation is NOT EXECUTED.

## Critical findings

- **Closed in CAD · Input copper short.** After import, the VIN_BUCK track overlapped C1's ground land. Moved the elbow and reran DRC, connectivity and schematic parity. The final reports show zero findings. Validate the actual assembly with continuity checks before power application.
- **Open for hardware · Faulted analog pin voltage.** A shorted high-side switch or external injection at J2 can sense above the 3.3 V rails. Define current-limited clamp and sequencing requirements before exposing a board to those faults. Native silicon protection requires separate tests. Keep bench bring-up inside the stated protected input range.

## High-priority findings

- **Open · Low-current accuracy.** SNS-02 remains failed. The engineering budget gives 2.087% at 100 mA, with approximately 107 mA crossing ±2%. Capture precision calibration and holdout residuals. Consider dynamic PGA or two-range sensing and rerun saturation and timing checks.
- **Open · Vendor-model execution.** SNVMBF9A failed parsing as shipped in ngspice compatibility mode. A private syntax experiment and bounded vector scope enabled setup, but yielded no accepted transient. Reproduce in native PSpice and validate the nominal waveform before extending protection tests.
- **Closed in CAD · Remote shunt taps.** Routed R1 sense inputs and the R2 low-side tap from their shunt lands. Gave housekeeping a branch separate from the R2 high-side sense trace. Retest reports show zero DRC or parity findings. The high-current hot-loop return, copper, thermal vias and physical sense error still need bench correlation.
- **Open · Real cadence and temperature freshness.** The ADC timing budget and host replay omit actual I²C bus timing and age-aware temperature scheduling. Validate GPIO pin map, pull-ups and watchdog on the MSPM0, then measure threshold latency including analog delay.
- **Closed in replay · Early filter interpretation.** The 12 ms switching trace did not settle a 10 ms analog pole. Direct playback falsely latched brownout and undervoltage. Appended a labeled analytical DC-settling extension and retested both SPICE-derived cases. The 18 replay checks passed.

## Medium-priority findings

- **Transient target missing from preliminary spec.** The behavioural load step dips near 4.57 V. Define duration and reset threshold with the customer before qualifying capacitor or compensation substitutions.
- **Loss and thermal omissions.** The protected-plane estimate has assumed transition times, core/drive allowance and board thermal resistances. A dedicated input-shunt and PCB copper term can improve the estimate. Compare with calibrated power and temperature data.
- **Aliasing and driving impedance.** A first-order 15.9 Hz pole attenuates switching energy in the linear model. Check mains-frequency aliases, mux kickback, capacitor bias and buffer stability on hardware.
- **Host integrity flags.** Stuck and communication-interrupt bit injection test the diagnostic response. A target needs an independent means to establish those bits.
- **ADC measurement plane.** The dashboard shows filtered per-channel proxies and simulation window traces. Direct switching ripple comes from the unfiltered load terminal. Replay temperature is a fixture.

## Low-priority findings

- **Procurement and land-pattern qualification.** Confirm exact passives, thermal pad paste aperture and package footprints with sourced parts and assembly capability.
- **Visualization rounding.** The dashboard shows rounded results. Raw metrics and requirement calculations remain available through evidence downloads.

## Verification limits

No physical tests, production release, regulatory assessment or manufacturer endorsement. Separate full-hardware gates cover PFM, overcurrent, short-circuit protection, thermal behaviour, EMC and target timing. There is no ML pipeline. [Verification results](verification.md) · [KiCad checks](../evidence/) · [Vendor attempt](../evidence/vendor-attempt.json)
