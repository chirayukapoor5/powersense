# Requirements verification

| ID | Test | Status | Evidence category | Actual |
| --- | --- | --- | --- | --- |
| PWR-01 | SP-01 | PASS | BEHAVIOURAL SIMULATION | 4.97372–5.01584 V; 12 forced-PWM corners |
| PWR-02 | SP-01 | PASS | BEHAVIOURAL SIMULATION | 4.97372–5.01584 V; 12 forced-PWM corners |
| PWR-03 | SP-02 | PASS | BEHAVIOURAL SIMULATION | 10.83 mVpp |
| PWR-04 | AN-01 | PASS | ANALYTICAL | 90.74% protected plane estimate |
| SNS-01 | AN-02 | PASS | ANALYTICAL | Voltage 0.594% |
| SNS-02 | AN-04 | FAIL | ANALYTICAL | Current 2.087% at 100 mA |
| SNS-03 | AN-03 | PASS | ANALYTICAL | 7.97 ms frame budget |
| DIA-01 | FW-01 | PASS | SOFTWARE-IN-THE-LOOP | 18/18 replays met expectations |
| DIA-02 | FW-01 | PASS | SOFTWARE-IN-THE-LOOP | 18/18 replays met expectations |
| DIA-03 | FW-01 | PASS | SOFTWARE-IN-THE-LOOP | 18/18 replays met expectations |
| DIA-04 | LAB-01 | BLOCKED | NOT VERIFIED | Physical evaluation not executed |

Median persistent-fault replay latency was 20 ms from the first observable frame.
These results establish behaviour within the stated test scope. Physical validation is NOT EXECUTED.
