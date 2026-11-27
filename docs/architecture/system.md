# System architecture

## Power domains and hardware

```mermaid
flowchart LR
  J["J1 · current-limited source"] --> F["Fuse and reverse diode"] --> TP1["TP1 · protected input"]
  TP1 --> R2["R2 · input shunt"] --> U1["U1 · 400 kHz buck"] --> L1["L1 + 4 × 22 µF"]
  L1 --> TP2["TP2 · pre-shunt feedback"] --> R1["R1 · load shunt"] --> TP3["TP3 · load"]
  TP1 --> U2["U2 · 3.3 V LDO"] --> V3["I²C, sensors, MCU harness"]
  TP2 -->|FB| U1
  JP["JP1 · manual EN"] --> U1
```

A common ground plane ties the input, LDO, power and load returns. Keep high di/dt return current near U1 and the input bypass. Reference the feedback network near exposed-pad ground. Keep sensitive sense traces away from SW, route to the shunt pads independently of load conductors and stitch the bypass returns to the continuous plane.

## Signal flow

```mermaid
flowchart LR
  V["TP1 + TP3"] --> D["Dividers + RC"] --> U4["TLV9062 followers"] --> A["Four isolation RC filters"]
  I["Input & output shunts"] --> IA["Two INA190A2"] --> A
  A --> U5["ADS1115 0x48"] --> M["I²C HAL / calibration"]
  T["TMP117 0x49"] --> M
  M --> F["Plausibility and debounce"] --> S["Latched state + bounded events"] --> L["Host CSV traces"]
  M --> FIL["Moving average and EWMA"]
  W["ngspice · independent high-bandwidth waveform"] --> WEB["Static dashboard"]
  L --> WEB
```

## Acquisition and communication sequence

```mermaid
sequenceDiagram
 participant H as Host or target scheduler
 participant A as ADS1115
 participant T as TMP117
 participant D as Diagnostic core
 loop Each 10 ms target frame
  loop Channels 0 to 3
   H->>A: Write single-shot MUX/PGA/rate configuration
   H->>A: Poll conversion ready within bounded slot
   A-->>H: Signed conversion
  end
  H->>T: Read when a new temperature conversion is due
  T-->>H: Temperature or status
  H->>D: Timestamped values and integrity bits
  D-->>H: State, latch and filters
 end
```

The desk replay reads eight CSV fields in a strict order and emits states through standard output. Hardware acquisition scheduling remains open. Base the target's clock and timestamp design on a monotonic counter and include temperature age explicitly. Watchdog servicing belongs at successful completion of bounded acquisition and communication tasks.

## Fault and evidence flow

```mermaid
flowchart LR
  X["Electrical deviation or integrity flag"] --> TH["Rule, hysteresis and 3-frame debounce"]
  TH --> F["FAULT → SAFE, latch retained"]
  F --> R["5 healthy frames plus acknowledgement → RECOVERY"]
  R --> N["NORMAL"]
  P["Physical faults"] --> HW["Regulator protection and bench supply current limit"]
  Q["Requirement ID"] --> T["Test ID and scope"]
  T --> O["Model, input, tool and output"]
  O --> MAN["Manifest → verification report and dashboard"]
```

SAFE is a supervisory state. JP1 retains hardware ownership of enable. A fused or disconnected source can remove both rails.
