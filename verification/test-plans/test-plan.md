# Verification plan

Run the analytical tests, ngspice, C++ host tests, evidence pipeline, web build and Playwright tests with the repository verification command. Links and status in the manifest identify acceptance criteria, evidence and scope.

| Test | Evidence type | Independent criterion |
| --- | --- | --- |
| SP-01 | Behavioural simulation | Each of 12 operating-corner means between 4.90 and 5.10 V |
| SP-02 | Behavioural simulation | Nominal late-window max minus min <50 mVpp using original time points |
| AN-01 | Analytical | Protected-plane nominal efficiency >85% with explicit assumed losses |
| AN-02 | Analytical | Worst-case voltage measurement budget ≤1% at the minimum specified readings |
| AN-03 | Analytical | Four conversion slots, I²C overhead and scheduling guard fit a 10 ms frame |
| AN-04 | Analytical | Worst-case current budget ≤2% at 0.1 A |
| FW-01 | Software-in-the-loop | Matching persistent fault masks under 100 ms, no spurious latches in negative controls |
| LAB-01 | Physical lab measurement | TP4 and communication remain live with JP1 open and protected input maintained |

Circuit validity requires monotonic valid time samples, expected fields, finite numbers and a complete transient. Acceptance remains model-scoped. Use the [laboratory guide](../../docs/laboratory-guide.md) for physical closure.
