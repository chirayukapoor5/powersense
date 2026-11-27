# Diagnostic rules

All electrical thresholds use timestamped raw but calibrated telemetry after analog filtering. Moving average (five readings) and EWMA (α=0.35) are displayed independently. Using the filtered digital series for protection would add threshold-dependent delay.

| Rule | Trigger | Evidence and alternative | Verification and action |
| --- | --- | --- | --- |
| Brownout | Vin <8.7 V, release ≥9 V | Input observation can also reflect divider error | Compare TP1 and DMM under load, then check cable drop |
| Undervoltage | Vout <4.75 V, release ≥4.90 V | Concurrent Iout rise supports overload. Load wiring or feedback also plausible | Capture TP2, TP3 and current |
| Overvoltage | Vout >5.25 V, release ≤5.10 V | Sense scaling or feedback can explain the report | Verify independent voltage and inspect FB |
| Overcurrent | Load >2.15 A, release ≤2.05 A | Report is sensitive to shunt gain and installation | Verify current independently and reduce load |
| Warm / Hot | 65°C / 80°C, 3°C hysteresis by default | Local board observation. Airflow, dissipation and placement are alternatives | Confirm with nearby thermocouple |
| Stale | No frame for 35 ms | Scheduler or link may be responsible | Confirm timer and observed frame sequence |
| Bus / Link | Explicit acquisition or transport bit | Integrity observation | Check addressing, pull-ups and communications |
| Clipped / implausible | Guarded voltage or invalid physical range | Amplifier or ADC clipping, invalid scaling and broken paths are possibilities | Check AIN, supply and sense gain |
| Stuck reported | External active-stimulus or driver integrity bit | Constant healthy values may appear identical in a quiescent node | Apply known stimulus under a valid test setup |

Default persistence is three consecutive frames. Fault bits can coexist. After FAULT the state becomes SAFE, then acknowledgement after five healthy frames enables RECOVERY. Host execution confirms state semantics. Physical shutdown, separate target watchdog, age-aware temperature scheduler and autonomous stuck-sensor identification remain open.
