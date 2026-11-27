export const defaults = {
  vin: 12,
  out: 5.016,
  load: 2,
  inductance: 8.2,
  capacitance: 66,
  shunt: 20,
  gain: 50,
};
export type Inputs = typeof defaults;
export function calculate(p: Inputs) {
  if (
    !Object.values(p).every(Number.isFinite) ||
    p.vin < 9 ||
    p.vin > 16 ||
    p.out < 1 ||
    p.out > p.vin * 0.82 ||
    p.load < 0.6 ||
    p.load > 2 ||
    p.inductance <= 0 ||
    p.inductance > 500 ||
    p.capacitance <= 0 ||
    p.capacitance > 2000 ||
    p.shunt <= 0 ||
    p.shunt > 200 ||
    p.gain < 1 ||
    p.gain > 500
  ) {
    throw new Error(
      "Enter 9–16 V input, 1 V ≤ output ≤ 82% of input, 0.6–2 A load and positive component values within the listed bounds.",
    );
  }
  const duty = (p.out + p.load * 0.085) / (p.vin - p.load * 0.025);
  const ripple = ((p.out + p.load * 0.085) * (1 - duty)) / (p.inductance * 0.4);
  const terminal = p.out - (p.load * p.shunt) / 1000;
  const shuntW = (p.load ** 2 * p.shunt) / 1000;
  const sense = (p.load * p.shunt * p.gain) / 1000;
  const peak = p.load + ripple / 2;
  const watts = terminal * p.load;
  const losses =
    (p.load ** 2 + ripple ** 2 / 12) * (0.085 + 0.025 * duty) +
    0.004 * p.vin * p.load +
    shuntW +
    p.vin * 0.025 +
    0.15;
  const messages = [];
  if (p.load <= ripple / 2)
    messages.push(
      "Inductor current reaches zero. The CCM results below are outside their valid range.",
    );
  if (4 - peak < 0.5)
    messages.push(
      "Peak current approaches or exceeds the assumed 4 A inductor saturation rating.",
    );
  if (sense > 3.0)
    messages.push("The current output exceeds the diagnostic guard band.");
  if (terminal < 4.9 || terminal > 5.1)
    messages.push("The loaded terminal falls outside the 5 V ±2% target.");
  if (duty > 0.85) messages.push("Duty cycle leaves limited timing margin.");
  return {
    duty,
    ripple,
    terminal,
    shuntW,
    sense,
    peak,
    efficiency: watts / (watts + losses),
    rippleMv: 1000 * ripple * (0.006 + 1 / (3.2 * p.capacitance)),
    messages,
  };
}
