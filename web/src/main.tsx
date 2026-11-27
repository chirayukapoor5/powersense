import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { calculate, defaults, type Inputs } from "./calculator";
import "./style.css";

const asset = (path: string) => import.meta.env.BASE_URL + path;
const repo = "https://github.com/chirayukapoor5/powersense";
const pages = {
  overview: "Overview",
  circuit: "Circuit",
  scope: "Oscilloscope",
  calculator: "Calculator",
  faults: "Fault lab",
  components: "Components",
  verify: "Verification",
  support: "Support",
} as const;
type Page = keyof typeof pages;
type Row = {
  requirement_id: string;
  test_id: string;
  target: string;
  actual: string;
  category: string;
  status: string;
  limitation: string;
};
type Metric = {
  name: string;
  output_mean_v: number;
  ripple_vpp: number;
  input_power_w: number;
  output_power_w: number;
  startup_peak_v: number;
  step_min_v: number;
  step_max_v: number;
  tool_version: string;
  model_digest_sha256: string;
};
type Replay = {
  name: string;
  category: string;
  latency_ms: number | null;
  onset_ms: number;
  expected_mask: number;
  passed: boolean;
  events: {
    ms: string;
    state: string;
    latched: string;
    vin_v: string;
    vout_v: string;
    load_a: string;
    board_c: string;
  }[];
};
type Summary = {
  metrics: Metric[];
  design: Record<string, number>;
  sense: Record<string, number>;
  requirements: Row[];
  replays: Replay[];
};
type Wave = [number, number, number, number, number];
const circuit = [
  [
    "Input protection",
    "F1 · D1 · TP1",
    "A fuse and series Schottky guard the low-voltage input. TP1 measures the protected plane.",
    "9–16 V at TP1",
  ],
  [
    "Buck converter",
    "U1 · L1 · TP2",
    "LMR33630ADDA switches at a nominal 400 kHz. The 8.2 µH inductor and four nominal 22 µF capacitors filter SW.",
    "5.016 V before the shunt",
  ],
  [
    "Load sense",
    "R1 · U3 · TP3",
    "The 20 mΩ high-side shunt drops 40 mV at 2 A. Dedicated Kelvin traces feed the INA190A2 current amplifier.",
    "1 V/A nominal",
  ],
  [
    "ADC and temperature",
    "U4 · U5 · U6",
    "The TLV9062 buffers both voltage dividers. The ADS1115 multiplexes four electrical channels and the TMP117 reports local temperature.",
    "125 µV per ADC code",
  ],
  [
    "Host diagnostics",
    "J3 · external MCU",
    "The MSPM0 LaunchPad interface is a proposed target. The same diagnostic core runs now as a C++ host replay.",
    "100 Hz design target",
  ],
  [
    "Housekeeping",
    "U2 · TP4",
    "The TPS7A1601 supplies 3.3 V from protected input so monitoring can continue when the buck is disabled and the input remains present.",
    "3.3 V nominal",
  ],
];
const parts = [
  [
    "LMR33630",
    "Synchronous buck · 36 V / 3 A",
    "400 kHz design has a published 5 V reference and current margin. Layout must control the exposed pad and hot loop.",
  ],
  [
    "TPS54331",
    "Asynchronous buck · 28 V / 3 A",
    "External catch diode adds loss. External compensation gives adjustment flexibility and increases design work.",
  ],
  [
    "TPS54202",
    "Synchronous buck · 28 V / 2 A",
    "A simpler integrated option operating at the top of its continuous-current rating for this load.",
  ],
  [
    "INA190",
    "Current sense · 50 V/V selected",
    "Lower offset suits the DC shunts. The lower bandwidth suits telemetry after filtering.",
  ],
  [
    "INA240",
    "Current sense · PWM rejection",
    "Enhanced rejection suits a rapidly switching common-mode waveform. The shunts in this design sit on DC rails.",
  ],
  [
    "TLV9062",
    "Dual 10 MHz unity-gain buffer",
    "Separates divider impedance from the multiplexed ADC input. Verify settling with the downstream RC.",
  ],
  [
    "ADS1115",
    "16-bit delta-sigma ADC",
    "860 conversions/s shared across channels. Four single shots fit the nominal frame budget.",
  ],
  [
    "TMP117",
    "Local board temperature",
    "Digital sensor tracks its own package temperature, which depends on placement and board heat flow.",
  ],
  [
    "TPS7A16",
    "Independent housekeeping LDO",
    "Wide input range supports monitoring during buck shutdown. Check dissipation at maximum input voltage.",
  ],
  [
    "MSPM0G3507",
    "Target evaluation",
    "LaunchPad offers onboard debug and native I²C. The checked-in firmware runs under a desktop HAL.",
  ],
];
const scenarios: Record<string, string> = {
  nominal: "Nominal · 12 V / 2 A",
  "load-step": "Load step · 0.25 → 2 A",
  "line-step": "Input step · 12 → 9 V",
  "cap-low": "Low effective capacitance",
  "esr-high": "Increased capacitor ESR",
  shutdown: "Buck disable",
  "no-load": "No load · forced PWM model",
};
const caseNotes: Record<string, string> = {
  overload:
    "Inspect actual load current and the shunt calibration. A load increase can explain a concurrent droop.",
  brownout:
    "Measure the protected input and 3.3 V housekeeping rails during the disturbance.",
  undervoltage:
    "Check the load transient, output capacitance and continuity between the rail and the load connector.",
  overvoltage:
    "Inspect the feedback divider and confirm the output reading with an independent DMM.",
  warming:
    "Check dissipation, thermal copper and sensor placement. Board temperature tracks local heating.",
  "adc-saturation":
    "Check divider ratio, gain, common-mode limits and ADC rail headroom.",
  "i2c-failure":
    "Check pull-ups, sensor power and address straps. Compare status against captured bus transactions.",
  "stuck-reported":
    "Confirm that the value remains unchanged under a known stimulus. The host replay injects a reported stuck status.",
};
const status = (s: string) => (
  <span className={`status ${s.toLowerCase()}`}>{s}</span>
);
const provenance = (s: string) => <span className="provenance">{s}</span>;
function readPage(): Page {
  const h = location.hash.slice(1);
  return Object.hasOwn(pages, h) ? (h as Page) : "overview";
}
async function getJson<T>(path: string, signal: AbortSignal): Promise<T> {
  const r = await fetch(asset("evidence/" + path), { signal });
  if (!r.ok) throw new Error(`Evidence unavailable (HTTP ${r.status}).`);
  return r.json() as Promise<T>;
}
function Header({ page }: { page: Page }) {
  return (
    <header className="top">
      <div className="top-inner">
        <a href="#overview" className="brand">
          <span className="brand-icon" aria-hidden="true">
            ∿
          </span>
          <span>
            PowerSense<small>POWER ELECTRONICS WORKBENCH</small>
          </span>
        </a>
        <a className="repo" href={repo}>
          GitHub ↗
        </a>
      </div>
      <nav aria-label="Workspaces">
        {Object.entries(pages).map(([key, label]) => (
          <a
            key={key}
            href={"#" + key}
            aria-current={page === key ? "page" : undefined}
          >
            {label}
          </a>
        ))}
      </nav>
    </header>
  );
}
function Board({ onSelect }: { onSelect?: (i: number) => void }) {
  return (
    <div className="blocks" aria-label="Signal flow">
      {circuit.map(([name, ref], i) =>
        onSelect ? (
          <button key={name} onClick={() => onSelect(i)}>
            <span>{i + 1}</span>
            {name}
            <small>{ref}</small>
          </button>
        ) : (
          <div key={name}>
            <span>{i + 1}</span>
            {name}
            <small>{ref}</small>
          </div>
        ),
      )}
    </div>
  );
}
function Overview({ data }: { data: Summary }) {
  const n = data.metrics.find((m) => m.name === "nominal")!;
  return (
    <>
      <div className="hero">
        <div className="hero-copy">
          <p className="eyebrow">DC SENSOR NODE · 9–16 V INPUT</p>
          <h1>
            Power supply
            <br />
            diagnostics
          </h1>
          <p>
            Trace a 5 V rail from converter design through switching waveforms,
            voltage and current sensing, and firmware fault detection.
          </p>
          <div className="actions">
            <a href="#scope" className="primary">
              Open oscilloscope <b>↗</b>
            </a>
            <a href="#verify">Review evidence →</a>
          </div>
        </div>
        <div className="hero-plot">
          <div>
            <span>TP3 · Load terminal</span>
            {provenance("BEHAVIOURAL SIMULATION")}
          </div>
          <ScopeChart
            name="nominal"
            mode="ripple"
            cursorA={4}
            cursorB={16}
            mini
          />
          <small>Switching waveform extract · 12 V input, 2 A load</small>
        </div>
      </div>
      <section className="metric-grid" aria-label="Nominal operating point">
        {[
          [
            n.output_mean_v.toFixed(3) + " V",
            "Load terminal",
            "BEHAVIOURAL SIMULATION",
          ],
          [
            (1000 * n.ripple_vpp).toFixed(1) + " mVpp",
            "Switching ripple",
            "BEHAVIOURAL SIMULATION",
          ],
          [
            (100 * data.design.efficiency).toFixed(1) + "%",
            "Efficiency estimate",
            "ANALYTICAL",
          ],
          ["2.00 A", "Model load", "BEHAVIOURAL SIMULATION"],
        ].map(([v, k, c]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>{v}</strong>
            {provenance(c)}
          </div>
        ))}
      </section>
      <section className="panel">
        <div className="section-head">
          <h2>System signal flow</h2>
          <a href="#circuit">Explore circuitry →</a>
        </div>
        <Board />
      </section>
      <section className="panel">
        <h2>Nominal power budget</h2>
        <div className="readout">
          <span>
            Switching model input<b>{n.input_power_w.toFixed(2)} W</b>
          </span>
          <span>
            Switching model output<b>{n.output_power_w.toFixed(2)} W</b>
          </span>
          <span>
            Analytical total loss allowance
            <b>{data.design.loss_w.toFixed(2)} W</b>
          </span>
        </div>
        <p className="fine">
          The switching model excludes the housekeeping supply. The analytical
          estimate includes its design allowance.
        </p>
      </section>
      <section className="foot-grid">
        <div className="panel">
          <h2>Nominal replay</h2>
          <p>Input 12 V · Temperature 30 °C (host fixture).</p>
          {status(
            data.replays.find((r) => r.name === "spice-nominal")?.events.at(-1)
              ?.state ?? "UNAVAILABLE",
          )}
        </div>
        <div className="panel">
          <h2>Verification</h2>
          <p>
            {data.requirements.filter((r) => r.status === "PASS").length}{" "}
            requirements met their stated simulation, analytical or host
            criteria.
          </p>
          <a href="#verify">Open requirements →</a>
        </div>
      </section>
    </>
  );
}
function Circuit() {
  const [part, setPart] = useState(1);
  const [name, ref, body, range] = circuit[part];
  return (
    <>
      <h1>Circuit explorer</h1>
      <section className="panel">
        <Board onSelect={setPart} />
        <div className="part">
          <p className="eyebrow">{ref}</p>
          <h2>{name}</h2>
          <p>{body}</p>
          <strong>{range}</strong>
        </div>
      </section>
      <section className="panel">
        <h2>Annotated schematic</h2>
        <a href={asset("docs/powersense-schematic.pdf")}>
          <img
            className="schematic"
            src={asset("docs/schematic-preview.png")}
            alt="KiCad wiring sheet showing labeled power, sensing, ADC and connector pins. Open the PDF for full size."
          />
        </a>
      </section>
      <section className="panel">
        <h2>Test points</h2>
        <table>
          <tbody>
            {[
              ["TP1", "Protected input"],
              ["TP2", "Feedback rail, pre-shunt"],
              ["TP3", "Customer load rail"],
              ["TP4", "Housekeeping 3.3 V"],
              ["TP5", "Switch node"],
              ["TP6", "Ground reference"],
            ].map(([k, v]) => (
              <tr key={k}>
                <th>{k}</th>
                <td>{v}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <a href={asset("docs/powersense-schematic.pdf")}>
          Download annotated schematic
        </a>
      </section>
    </>
  );
}
function useWave(name: string) {
  const [wave, setWave] = useState<Wave[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    const abort = new AbortController();
    setWave([]);
    setError("");
    getJson<Wave[]>(name + ".json", abort.signal)
      .then(setWave)
      .catch((e) => {
        if (!abort.signal.aborted) setError(String(e));
      });
    return () => abort.abort();
  }, [name]);
  return { wave, error };
}
function windowData(wave: Wave[], mode: string) {
  return wave
    .filter((r) =>
      mode === "ripple"
        ? r[0] >= 0.01197
        : mode === "step"
          ? r[0] >= 0.0065 && r[0] <= 0.0095
          : r[0] <= 0.01197,
    )
    .map((r) => ({
      time: mode === "ripple" ? (r[0] - 0.01197) * 1e6 : r[0] * 1000,
      volts: r[1],
      amps: r[2],
      input: r[3],
      adc: r[4],
    }));
}
function Trace({
  rows,
  mode,
  cursorA,
  cursorB,
  mini,
  signal = "volts",
}: {
  rows: ReturnType<typeof windowData>;
  mode: string;
  cursorA: number;
  cursorB: number;
  mini?: boolean;
  signal?: "volts" | "amps" | "input" | "adc";
}) {
  const unit = mode === "ripple" ? "µs" : "ms";
  return (
    <div
      className={mini ? "plot mini" : "plot"}
      role="img"
      aria-label={`Simulated ${signal} trace, time in ${unit}`}
    >
      <ResponsiveContainer width="100%" height="100%">
        <LineChart
          data={rows}
          margin={{
            top: 12,
            right: 12,
            bottom: mini ? 4 : 20,
            left: mini ? 0 : 4,
          }}
        >
          <CartesianGrid
            strokeDasharray="3 5"
            stroke={mini ? "#3a5b58" : "#cdd9d7"}
          />
          <XAxis
            type="number"
            dataKey="time"
            domain={["dataMin", "dataMax"]}
            tickFormatter={(x) => Number(x).toFixed(mode === "ripple" ? 0 : 1)}
            stroke={mini ? "#b4cfca" : "#42605e"}
            label={
              mini
                ? undefined
                : {
                    value: "Time (" + unit + ")",
                    position: "insideBottom",
                    offset: -10,
                  }
            }
          />
          <YAxis
            type="number"
            domain={["auto", "auto"]}
            tickFormatter={(x) => Number(x).toFixed(mode === "ripple" ? 3 : 1)}
            stroke={mini ? "#b4cfca" : "#42605e"}
            width={54}
          />
          <Tooltip
            labelFormatter={(v) => Number(v).toFixed(3) + " " + unit}
            formatter={(v) => [
              Number(v).toFixed(5),
              signal === "amps" ? "Load (A)" : "Voltage (V)",
            ]}
          />
          {!mini && (
            <>
              <ReferenceLine
                x={cursorA}
                stroke="#af5824"
                strokeDasharray="5 5"
              />
              <ReferenceLine
                x={cursorB}
                stroke="#226faa"
                strokeDasharray="5 5"
              />
            </>
          )}
          <Line
            type="linear"
            dataKey={signal}
            stroke={mini ? "#75e6c7" : "#147b69"}
            strokeWidth={mini ? 2 : 1.7}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
function ScopeChart({
  name,
  mode,
  cursorA,
  cursorB,
  mini,
}: {
  name: string;
  mode: string;
  cursorA: number;
  cursorB: number;
  mini?: boolean;
}) {
  const { wave, error } = useWave(name);
  return error ? (
    <p role="alert">{error}</p>
  ) : wave.length ? (
    <Trace
      rows={windowData(wave, mode)}
      mode={mode}
      cursorA={cursorA}
      cursorB={cursorB}
      mini={mini}
    />
  ) : (
    <p>Loading waveform…</p>
  );
}
function Scope({ data }: { data: Summary }) {
  const [name, setName] = useState("nominal"),
    [mode, setMode] = useState("full");
  const [signal, setSignal] = useState<"volts" | "amps" | "input" | "adc">(
    "volts",
  );
  const [a, setA] = useState(6),
    [b, setB] = useState(8);
  const { wave, error } = useWave(name);
  const rows = windowData(wave, mode);
  const selected = data.metrics.find((m) => m.name === name);
  const values = rows.map((r) => r[signal]);
  const cursor = (target: number) =>
    rows.reduce(
      (best, r) =>
        Math.abs(r.time - target) < Math.abs(best.time - target) ? r : best,
      rows[0],
    );
  const stepView = mode === "step";
  const onset = stepView ? 0.007 : 0;
  const analysisWindow = wave.filter(
    ([t]) => t >= onset && t < (stepView ? 0.012 : 0.007),
  );
  let lastOutside = -1;
  analysisWindow.forEach(([, voltage], index) => {
    if (voltage < 4.9 || voltage > 5.1) lastOutside = index;
  });
  const firstStableSample = analysisWindow[lastOutside + 1];
  const settling = firstStableSample
    ? (firstStableSample[0] - onset) * 1000
    : undefined;
  const peak = stepView ? selected?.step_max_v : selected?.startup_peak_v;
  const overshoot = peak === undefined ? undefined : Math.max(0, peak - 5);
  const unit = signal === "amps" ? "A" : "V";
  return (
    <>
      <h1>Virtual oscilloscope</h1>
      <section className="panel">
        {provenance("BEHAVIOURAL SIMULATION")}
        <div className="controls">
          <label>
            Simulation scenario
            <select value={name} onChange={(e) => setName(e.target.value)}>
              {Object.entries(scenarios).map(([k, v]) => (
                <option key={k} value={k}>
                  {v}
                </option>
              ))}
            </select>
          </label>
          <label>
            Timebase
            <select
              value={mode}
              onChange={(e) => {
                setMode(e.target.value);
                setA(e.target.value === "ripple" ? 4 : 7);
                setB(e.target.value === "ripple" ? 16 : 8);
              }}
            >
              <option value="full">Startup · 12 ms</option>
              <option value="step">7 ms trigger · 3 ms</option>
              <option value="ripple">Final 30 µs · switching detail</option>
            </select>
          </label>
          <label>
            Channel
            <select
              value={signal}
              onChange={(e) => setSignal(e.target.value as typeof signal)}
            >
              <option value="volts">TP3 · Load voltage</option>
              <option value="amps">Load current</option>
              <option value="input">Protected input</option>
              <option value="adc">Filtered ADC input</option>
            </select>
          </label>
          <label>
            Cursor A ({mode === "ripple" ? "µs" : "ms"})
            <input
              type="number"
              step=".1"
              value={a}
              onChange={(e) => setA(Number(e.target.value))}
            />
          </label>
          <label>
            Cursor B ({mode === "ripple" ? "µs" : "ms"})
            <input
              type="number"
              step=".1"
              value={b}
              onChange={(e) => setB(Number(e.target.value))}
            />
          </label>
        </div>
        {error ? (
          <p role="alert">{error}</p>
        ) : rows.length ? (
          <>
            <Trace
              rows={rows}
              mode={mode}
              signal={signal}
              cursorA={a}
              cursorB={b}
            />
            <div className="readout">
              <span>
                Viewport peak-to-peak{" "}
                <b>
                  {(Math.max(...values) - Math.min(...values)).toFixed(4)}{" "}
                  {unit}
                </b>
              </span>
              <span>
                Cursor Δ{" "}
                <b>
                  {(cursor(b)[signal] - cursor(a)[signal]).toFixed(4)} {unit}
                </b>
              </span>
              <span>
                Peak above 5 V <b>{overshoot?.toFixed(3)} V</b>
              </span>
              <span>
                {stepView ? "Step" : "Startup"} settling to ±2%{" "}
                <b>
                  {typeof settling === "number"
                    ? settling.toFixed(2) + " ms"
                    : "Outside window"}
                </b>
              </span>
            </div>
          </>
        ) : (
          <p>Loading waveform…</p>
        )}
        <p className="fine">
          The cursor snaps to the nearest displayed sample. Release ripple
          metrics use the original ngspice time points. The ADS1115 channel
          shows a filtered proxy.
        </p>
      </section>
    </>
  );
}
const fieldLabels: Record<keyof Inputs, string> = {
  vin: "Input voltage (V)",
  out: "Pre-shunt output (V)",
  load: "Load current (A)",
  inductance: "Inductance (µH)",
  capacitance: "Effective capacitance (µF)",
  shunt: "Shunt resistance (mΩ)",
  gain: "Amplifier gain (V/V)",
};
function Calculator() {
  const [form, setForm] = useState<Record<keyof Inputs, string>>(
    Object.fromEntries(
      Object.entries(defaults).map(([k, v]) => [k, String(v)]),
    ) as Record<keyof Inputs, string>,
  );
  const keys = Object.keys(defaults) as (keyof Inputs)[];
  let output: ReturnType<typeof calculate> | undefined,
    error = "";
  try {
    output = calculate(
      Object.fromEntries(
        keys.map((k) => [k, form[k].trim() ? Number(form[k]) : NaN]),
      ) as Inputs,
    );
  } catch (e) {
    error = e instanceof Error ? e.message : String(e);
  }
  return (
    <>
      <h1>Design calculator</h1>
      <section className="panel">
        {provenance("ANALYTICAL · CCM AT 400 kHz")}
        <div className="controls">
          {keys.map((k) => (
            <label key={k}>
              {fieldLabels[k]}
              <input
                type="number"
                step="any"
                value={form[k]}
                onChange={(e) => setForm({ ...form, [k]: e.target.value })}
              />
            </label>
          ))}
        </div>
        <p className="fine">
          Component bounds are 0–500 µH, 0–2,000 µF, 0–200 mΩ and gain 1–500
          V/V. Inductance, capacitance and shunt must be positive.
        </p>
        {error && (
          <p className="warn" role="alert">
            {error}
          </p>
        )}
        {output && (
          <>
            <div className="readout">
              {[
                ["Duty cycle", output.duty * 100, "%"],
                ["Inductor ripple", output.ripple, "A"],
                ["Output ripple", output.rippleMv, "mVpp"],
                ["Peak current", output.peak, "A"],
                ["Sense output", output.sense, "V"],
                ["Shunt loss", output.shuntW, "W"],
                ["Efficiency estimate", output.efficiency * 100, "%"],
                ["Loaded terminal", output.terminal, "V"],
              ].map(([key, value, units]) => (
                <span key={key}>
                  {key}
                  <b>
                    {Number(value).toFixed(2)} {units}
                  </b>
                </span>
              ))}
            </div>
            {output.messages.map((m) => (
              <p key={m} className="warn">
                {m}
              </p>
            ))}
          </>
        )}
      </section>
    </>
  );
}
function Faults({ data }: { data: Summary }) {
  const [name, setName] = useState("brownout");
  const model = data.replays.find((r) => r.name === name)!;
  return (
    <>
      <h1>Fault diagnostic lab</h1>
      <section className="panel">
        {provenance(model.category)}
        <div className="controls">
          <label>
            Replay case
            <select value={name} onChange={(e) => setName(e.target.value)}>
              {data.replays.map((r) => (
                <option value={r.name} key={r.name}>
                  {r.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="readout">
          <span>
            Detection latency
            <b>
              {model.latency_ms === null
                ? "No latched event"
                : model.latency_ms + " ms"}
            </b>
          </span>
          <span>
            Expected fault mask<b>{"0x" + model.expected_mask.toString(16)}</b>
          </span>
          <span>
            Test disposition<b>{model.passed ? "PASS" : "FAIL"}</b>
          </span>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {[
                  "Time (ms)",
                  "State",
                  "Latch",
                  "Input (V)",
                  "Output (V)",
                  "Load (A)",
                  "Board (°C)",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {model.events.map((e) => (
                <tr key={e.ms}>
                  <td>{e.ms}</td>
                  <td>{status(e.state)}</td>
                  <td>{"0x" + Number(e.latched).toString(16)}</td>
                  <td>{e.vin_v || "—"}</td>
                  <td>{e.vout_v || "—"}</td>
                  <td>{e.load_a || "—"}</td>
                  <td>{e.board_c || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <h2>Troubleshooting</h2>
        <p>
          {caseNotes[name] ||
            "Compare the recorded measurements and status with the injected condition, then confirm the signal independently at the corresponding test point."}
        </p>
      </section>
    </>
  );
}
function Verify({ data }: { data: Summary }) {
  return (
    <>
      <h1>Verification centre</h1>
      <section className="panel">
        <div className="section-head">
          <h2>Requirements traceability</h2>
          <a href={asset("evidence/manifest.json")}>Evidence manifest</a>
        </div>
        <div className="scroll">
          <table>
            <thead>
              <tr>
                {["ID", "Target", "Result", "Evidence", "Scope"].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.requirements.map((r) => (
                <tr key={r.requirement_id}>
                  <th>{r.requirement_id}</th>
                  <td>{r.target}</td>
                  <td>
                    {status(r.status)}
                    <br />
                    {r.actual}
                  </td>
                  <td>
                    {r.test_id}
                    <br />
                    {r.category}
                  </td>
                  <td>{r.limitation}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className="panel">
        <h2>Model provenance</h2>
        <p>
          {data.metrics[0]?.tool_version} · generic switched plant with averaged
          sensing and a behavioural PI controller.
        </p>
        <code className="hash">{data.metrics[0]?.model_digest_sha256}</code>
        <p>
          Vendor PSpice, target timing and physical evaluation are open
          verification items.
        </p>
      </section>
    </>
  );
}
function Components() {
  return (
    <>
      <h1>Component selection advisor</h1>
      <div className="cards">
        {parts.map(([part, spec, rationale]) => (
          <article className="panel" key={part}>
            <small>{spec}</small>
            <h2>{part}</h2>
            <p>{rationale}</p>
            <a href={"https://www.ti.com/product/" + part}>
              TI product documentation ↗
            </a>
          </article>
        ))}
      </div>
    </>
  );
}
function Support() {
  return (
    <>
      <h1>Engineering support</h1>
      <div className="cards">
        {[
          [
            "Application note",
            "Design rationale, calculations, evidence and open verification items.",
            "application-note.pdf",
          ],
          [
            "Circuit reference",
            "Annotated schematic and test points.",
            "powersense-schematic.pdf",
          ],
          [
            "Laboratory guide",
            "Proposed current-limited low-voltage procedures, with measurement tables.",
            "laboratory-guide.md",
          ],
          [
            "Fictional customer cases",
            "Load transients, current calibration, heating, resets and noisy readings.",
            "customer-cases.md",
          ],
          [
            "Design review",
            "Architecture, tolerances, hardware questions and release gates.",
            "design-review.md",
          ],
          [
            "Quick start",
            "Dashboard navigation, evidence labels and how to reproduce the analysis.",
            "quick-start.md",
          ],
        ].map(([title, desc, path]) => (
          <article className="panel" key={path}>
            <h2>{title}</h2>
            <p>{desc}</p>
            <a href={asset("docs/" + path)}>Open document ↗</a>
          </article>
        ))}
      </div>
      <section className="panel">
        <h2>Frequently asked questions</h2>
        <details>
          <summary>Where is high-frequency ripple measured?</summary>
          <p>
            At TP3 in SPICE or with a short-ground, bandwidth-limited bench
            probe.
          </p>
        </details>
        <details>
          <summary>How can I check a failed current reading?</summary>
          <p>
            Compare against a reference meter, verify Kelvin connections and
            check the amplifier for clipping before fitting calibration
            coefficients.
          </p>
        </details>
        <details>
          <summary>What does SAFE mean?</summary>
          <p>
            The firmware has latched a supervisory fault and is awaiting
            recovery. The circuit has manual hardware enable.
          </p>
        </details>
      </section>
    </>
  );
}
function App() {
  const [page, setPage] = useState<Page>(readPage),
    [data, setData] = useState<Summary>(),
    [error, setError] = useState("");
  useEffect(() => {
    const f = () => {
      setPage(readPage());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", f);
    return () => window.removeEventListener("hashchange", f);
  }, []);
  useEffect(() => {
    const ctrl = new AbortController();
    getJson<Summary>("summary.json", ctrl.signal)
      .then(setData)
      .catch((e) => {
        if (!ctrl.signal.aborted) setError(String(e));
      });
    return () => ctrl.abort();
  }, []);
  return (
    <>
      <a
        className="skip"
        href="#content"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("content")?.focus();
        }}
      >
        Skip to content
      </a>
      <Header page={page} />
      <main id="content" tabIndex={-1}>
        {page === "circuit" ? (
          <Circuit />
        ) : page === "calculator" ? (
          <Calculator />
        ) : page === "components" ? (
          <Components />
        ) : page === "support" ? (
          <Support />
        ) : !data ? (
          error ? (
            <p className="warn" role="alert">
              {error} Run the repository verification pipeline to generate data.
            </p>
          ) : (
            <p>Loading engineering evidence…</p>
          )
        ) : page === "overview" ? (
          <Overview data={data} />
        ) : page === "scope" ? (
          <Scope data={data} />
        ) : page === "faults" ? (
          <Faults data={data} />
        ) : (
          <Verify data={data} />
        )}
      </main>
      <footer>
        <strong>PowerSense</strong>
        <p>
          Independent engineering portfolio project. Unaffiliated with Texas
          Instruments. Physical laboratory validation has not been performed.
        </p>
        <a href={repo}>Source repository ↗</a>
      </footer>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
