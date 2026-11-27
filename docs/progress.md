# Engineering progress ledger

| Gate | Decision, result and remaining work |
| --- | --- |
| 1 · Requirements and selection | Complete. Eleven requirements link to acceptance tests. Researched TI alternatives and selected the 400 kHz LMR33630, INA190A2, TLV9062, ADS1115, TMP117 and TPS7A1601. |
| 2 · Analog design | Preliminary design complete. Independent calculations cover CCM, voltage headroom, acquisition and losses. SNS-02 remains open at the 100 mA limit. Loop and faulted front-end ratings need physical review. |
| 3 · Simulation | Tier B executed 21 scenarios and saved real waveforms. A repeat run corrected a disk-capacity failure caused by retaining transient intermediates. Tier A ngspice compatibility failed to produce an accepted waveform. |
| 4 · PCB design | Editable two-layer PCB and schematic complete for prototype review. Found and corrected VIN clearance and other CAD findings. KiCad 10.0.8 ERC, DRC, unconnected-items and schematic parity checks report zero. Remaining task is physical build/layout validation. |
| 5 · Firmware | Portable C++ host and drivers compiled. Ten CTest groups and 18 replays exercise state transitions, timeout, bounded events, parsing and signal faults. MSPM0 firmware integration and on-target timing remain open. |
| 6 · Customer application | Static React/TypeScript workbench, evidence ingestion, customer cases and production build implemented. Passed local and HTTPS browser tests for desktop, mobile and support downloads. |
| 7 · Engineering audit | Scope and deficiencies documented in the independent audit. Release gaps include SNS-02, vendor-specific simulation, physical sensing, tool parity on target and lab tests. |
| 8 · Portfolio preview | Public GitHub repository and free HTTPS Pages deployment verified. Tagged release gate remains open with hardware evidence outstanding. |

[Requirements and evidence](../verification/reports/verification.md) · [Audit](../verification/reports/audit.md)
