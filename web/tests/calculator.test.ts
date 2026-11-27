import assert from "node:assert/strict";
import { test } from "node:test";
import { calculate, defaults } from "../src/calculator.ts";
test("nominal hand check", () => {
  const result = calculate(defaults);
  assert.ok(Math.abs(result.duty - 0.434) < 0.001);
  assert.ok(Math.abs(result.ripple - 0.895) < 0.004);
  assert.equal(result.sense, 2);
  assert.equal(result.shuntW, 0.08);
});
test("bounds and unmodelled operating modes", () => {
  assert.throws(() => calculate({ ...defaults, vin: 0 }));
  assert.throws(() => calculate({ ...defaults, gain: NaN }));
  assert.ok(
    calculate({ ...defaults, gain: 100 }).messages.some((m) =>
      m.includes("guard band"),
    ),
  );
  assert.ok(
    calculate({ ...defaults, inductance: 1 }).messages.some((m) =>
      m.includes("CCM"),
    ),
  );
});
