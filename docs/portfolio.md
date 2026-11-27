# Career portfolio

**PowerSense**

Intelligent Power Management and Mixed-Signal Diagnostic Platform

## Résumé bullets

- Designed a 12 V nominal to 5 V mixed-signal reference design and ran 21 reproducible ngspice switching scenarios, including 12 DC corners, with provenance-linked waveform evidence.
- Built a C++17 diagnostics core with calibration, debounce, bounded fault history and controlled recovery. Verified 18 deterministic host replay cases, including persistent electrical recognition in 20 ms from the first observable frame.
- Delivered a KiCad prototype and React workbench tracing model results to test criteria, including a quantified 2.087% analytical error budget at 100 mA against a ±2% target.

## LinkedIn Featured description

Explore an independent 5 V sensor-node design with reproducible switch-level models, high-side sensing, host fault replay and an instrument-style web view. The project records what was simulated, which targets remain open and how to reproduce the results.

## LinkedIn announcement draft

I built PowerSense to practise the engineering work behind an applications-support investigation. It combines a nominal 12 V-to-5 V design based on the TI LMR33630 reference circuit, a four-channel measurement chain and a C++ fault monitor.

In the generic ngspice model, the 12 DC corners held the load terminal between 4.974 and 5.016 V. The load-step trace showed a temporary dip, and the analytical current budget missed ±2% at 100 mA. Both findings have reproducible inputs and clear follow-up tests in the repository.

The demo lets reviewers inspect waveforms, change analytical design inputs and replay faults. The board is unmanufactured and physical validation is planned. PowerSense is an independent project, unaffiliated with Texas Instruments.

## Ninety-second demo

- **0:00–0:15.** Open Overview. Introduce the sensor-node reset problem, the nominal 12 V input and the grounded 5 V output reference.
- **0:15–0:30.** Point out the independent LDO, two shunts and buffered voltage dividers in Circuit.
- **0:30–0:50.** Select Load step and the 7 ms window. Explain short transient droop and why an ADC that reports 100 frames/s can miss it. Switch to the nominal high-bandwidth ripple view.
- **0:50–1:05.** Show the 100 mA budget failure in Verification and identify offset as a practical contributor.
- **1:05–1:20.** Replay overload. Observe FAULT, SAFE and timing from the first affected host frame.
- **1:20–1:30.** Open the evidence manifest and mention the KiCad and bench validation status.

## Case study

A sensor-node designer needs to distinguish source sag, load disturbance and bad telemetry. PowerSense compares TI devices, models the buck and signal chain, routes a prototype and connects engineering evidence to customer-facing diagnosis. The resulting workflow reproduces simulated conditions and connects each result to test methods and open questions. Its strongest engineering outcomes are quantitative model traceability and an explicit low-current requirement miss.

## Applications Engineering skills

| Skill area | Evidence |
| --- | --- |
| Analog and power conversion | Device trade study, CCM equations, switch-level and tolerance models |
| Embedded C and C++ | Portable HAL, register-level drivers, state machine, CTest and host replay |
| Circuit debugging | SPICE waveforms, voltage/current guard conditions, failure-mode analysis |
| PCB and measurement | KiCad source, ERC/DRC and proposed probe/correlation methods |
| Customer communication | Five case studies, application note, lab guide and engineering dashboard |
| Technical ownership | Reproducible build, evidence and independently scoped acceptance criteria |

This mapping uses TI's Applications Engineering Intern posting 25017537 as the reference for the role. Component analysis addresses analog circuitry and product selection. Native KiCad files address schematic and layout literacy. The fictional cases and replay evidence practise design review, debugging and technical support. The interview deck and support notes support technical training. [TI careers posting 25017537](https://careers.ti.com/en/sites/CX/job/25017537/)
