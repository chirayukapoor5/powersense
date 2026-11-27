# PowerSense completion report

**Public development preview · 0.1.0 · 27 November 2026**

[GitHub repository](https://github.com/chirayukapoor5/powersense) · [HTTPS dashboard](https://chirayukapoor5.github.io/powersense/) · [GitHub Actions](https://github.com/chirayukapoor5/powersense/actions/workflows/verification.yml) · [First verified build and deployment](https://github.com/chirayukapoor5/powersense/actions/runs/45978251352)

## Engineering deliverables

| Area | Implementation and technical result |
| --- | --- |
| Selected devices | LMR33630ADDA 400 kHz converter, INA190A2 (two DC shunts), TLV9062, ADS1115, TMP117A and TPS7A1601. The J3 harness is reserved for an MSPM0G3507 implementation. |
| Architecture | 9–16 V protected input, 5 V output and independent 3.3 V housekeeping. Current-sense shunts reside on the input and load rails, with divider followers and per-channel filters ahead of multiplexed acquisition. |
| Electrical calculations | Typical 43.4% nonideal duty, 0.896 App inductor ripple, 2.45 A peak, 40 mV output-shunt drop, 125 µV ADC code, 7.97 ms analytical acquisition frame, 90.74% estimated protected-plane efficiency. |
| Switching simulation | 21 executions using ngspice 47 on Windows. Generic synchronous switching stage with PI command, inductor DCR, capacitor ESR and sensor proxies. Tier A PSpice compatibility did not produce an accepted waveform. |
| Circuit outcomes | 4.97372–5.01584 V across 12 DC corners, 10.83 mVpp at 12 V/2 A and approximately 4.57 V minimum during the 0.25-to-2 A step. The virtual scope displays source waveforms. |
| Requirements | Nine criteria pass within their assigned analytical, behavioural or host scopes. One fails (SNS-02, 2.087% at 100 mA). One is blocked pending a physical board (DIA-04). |
| Software verification | 14 Python tests, 10 CTest groups, 18 host replays, 2 TypeScript tests and 3 local browser tests passed. This totals 47 software checks and replay scenarios. The 21 SPICE executions and CAD checks are counted separately. |
| Coverage | 100% of Python calculation lines, 92.98% of C++ diagnostic-core lines and 90.32% of C++ driver lines in the indicated local configurations. |
| Firmware | Builds as C++17 with MinGW GCC on Windows and in Ubuntu CI. Persistent synthetic electrical symptoms latch in 20 ms from the first observable frame. Host processing throughput is recorded separately. |
| PCB | KiCad 10.0.8 ERC, DRC, unrouted items and schematic parity each report zero. Two-layer, unmanufactured prototype. The design archive includes custom library sources, previews and Gerber/drill review exports. |
| Physical validation | NOT EXECUTED. Current-limited bring-up and instrument procedures are in the laboratory guide. |
| Release and commit | The public repository shows the development commit history. The manifest records the computation source digest and the commit checked out during verification. The tagged release gate is open. |

## Disposition by scope

| Completion status | Scope |
| --- | --- |
| Fully implemented and verified | Analytical package, seeded sensitivity study, switching fixtures, host diagnostic and acquisition-driver tests, fault lab, production static application and CAD checks. These results use the scoped test methods in the manifest. |
| Implemented but not fully verified | The complete KiCad electrical prototype, local temperature measurement plan, input reverse protection, signal conditioning and independent housekeeping topology. Physical behaviour requires bench work. |
| Partially implemented | MCU interface and target-independent driver code. Target HAL, actual bus scheduler, watchdog, temperature freshness and MCU timing remain open. |
| Blocked | Device-specific transient/protection evidence needs native PSpice or confirmed model compatibility. Physical acceptance requires an assembled PCB and supervised instrumentation. |
| Not implemented | Autonomous hardware shutdown, dedicated target emulation, and machine learning. The state machine reports faults and JP1 owns converter enable. |

## Release-critical trade-offs

The synchronous 3 A converter reduces part count and avoids the external diode loss from an asynchronous stage. Internal compensation and effective capacitor requirements constrain hardware changes. The output shunt sits outside the regulation loop and produces 40 mV drop at 2 A. Independent linear housekeeping preserves observability during buck disable with adequate TP1 input, while adding loss and heat. The 15.9 Hz sensing pole limits aliasing but adds threshold-dependent delay. Generic simulation can investigate sensitivity and waveform shape. Vendor control, PFM, short circuit, EMC and thermal performance require separate verification.

The engineering audit found and corrected PCB copper overlap, schematic parity issues, off-shunt sense taps and misleading replay of a partially charged ADC filter. The 100 mA accuracy failure and full hardware acceptance remain open. Evidence supports a credible public portfolio preview and a basis for bench review. [Independent audit](audit.md) · [Requirements and outcomes](verification.md)

## Documents and reproduction

- [Application note](../../docs/application-note/powersense-application-note.pdf) · [Executive summary](../../docs/application-note/powersense-executive-summary.pdf) · [Interview deck](../../docs/presentation/powersense-interview.pptx)
- [System architecture](../../docs/architecture/system.md) · [Component sources](../../docs/datasheet-register.csv) · [Design review](../../docs/design-review.md)
- [Waveforms and test evidence](../evidence/) · [Editable schematic and layout](../../hardware/kicad/) · [Laboratory guide](../../docs/laboratory-guide.md)
- [Customer cases](../../docs/customer-cases.md) · [Interview practice](../../docs/interview.md) · [Portfolio material](../../docs/portfolio.md)

After installing the documented Python, C++, Node, browser and simulation tools, run `make setup && make verify` on Linux or `.venv\Scripts\python.exe scripts\verify.py --ngspice <exe> --kicad <exe>` in PowerShell. See [setup and deployment](../../README.md) for platform-specific details.
