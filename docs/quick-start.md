# Customer quick start

1. Open **Overview** and compare the nominal model values against the requirements. Review the evidence label under each metric.
2. Open **Circuit** and select each power and sense stage. Use the schematic download to find TP1 protected input, TP2 feedback rail, TP3 load terminal and TP4 housekeeping.
3. In **Oscilloscope**, select **Load step** and the **Trigger at 7 ms** timebase. Switch between load current and voltage, then place the two cursors. **Final 30 µs** shows the switching window.
4. In **Calculator**, vary input voltage, capacitance or shunt value. Observe efficiency, ripple and headroom from analytical CCM equations.
5. In **Fault lab**, select **overload**. Read the timestamps for FAULT and SAFE and compare them with the injected condition and proposed checks.
6. In **Verification**, inspect the requirement scope and download the evidence manifest. **Support** links the design review, customer cases and lab guide.

Use the public demo when available. For local reproduction, see the repository README. Physical testing requires a supervised current-limited DC setup and a reviewed board.
