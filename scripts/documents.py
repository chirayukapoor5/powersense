"""Create the application note and the one-page executive summary from evidence."""

import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/application-note"
EVIDENCE = ROOT / "verification/evidence"
INK = colors.HexColor("#112c2b")
TEAL = colors.HexColor("#096354")
PALE = colors.HexColor("#e8f2ee")
GRAY = colors.HexColor("#41605a")
STYLES = {
    "title": ParagraphStyle(
        "title",
        fontName="Helvetica-Bold",
        fontSize=33,
        leading=36,
        textColor=INK,
        spaceAfter=17,
        splitLongWords=False,
    ),
    "heading": ParagraphStyle(
        "heading",
        fontName="Helvetica-Bold",
        fontSize=21,
        leading=25,
        spaceBefore=3,
        spaceAfter=16,
        textColor=INK,
    ),
    "body": ParagraphStyle(
        "body", fontName="Helvetica", fontSize=11, leading=17, textColor=INK, spaceAfter=12, alignment=TA_LEFT
    ),
    "caption": ParagraphStyle(
        "caption", fontName="Helvetica", fontSize=9, leading=13, textColor=GRAY, spaceAfter=11
    ),
    "kicker": ParagraphStyle(
        "kicker", fontName="Helvetica-Bold", fontSize=9, leading=13, textColor=TEAL, spaceAfter=14
    ),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.8, leading=12, textColor=INK),
}


def safe(value):
    replacements = {
        "–": "-",
        "—": "-",
        "µ": "u",
        "Ω": "ohm",
        "²": "^2",
        "Δ": "delta",
        "→": " to ",
        "×": "x",
        "≤": "<=",
        "≥": ">=",
    }
    for source, replacement in replacements.items():
        value = value.replace(source, replacement)
    return escape(value)


def para(text, style="body"):
    return Paragraph(safe(text), STYLES[style])


def table(rows, widths):
    t = Table([[para(str(c), "cell") for c in row] for row in rows], colWidths=widths, hAlign="LEFT")
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), PALE),
                ("LINEBELOW", (0, 0), (-1, 0), 0.8, TEAL),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#d5e2db")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    return t


def frame(canvas, doc):
    w, h = letter
    canvas.setFillColor(TEAL)
    canvas.rect(0, h - 13, w, 13, fill=1, stroke=0)
    canvas.setStrokeColor(colors.HexColor("#bed4cc"))
    canvas.line(48, 52, w - 48, 52)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY)
    canvas.drawString(48, 36, "POWERSENSE  /  INDEPENDENT ENGINEERING PROJECT")
    canvas.drawRightString(w - 48, 36, f"{doc.page:02d}")


def book(path, story, title):
    doc = SimpleDocTemplate(
        str(path),
        pagesize=letter,
        leftMargin=48,
        rightMargin=48,
        topMargin=58,
        bottomMargin=70,
        title=title,
        author="PowerSense",
    )
    doc.build(story, onFirstPage=frame, onLaterPages=frame)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    read = lambda name: json.loads((EVIDENCE / name).read_text(encoding="utf-8"))  # noqa: E731
    metrics = {row["name"]: row for row in read("metrics.json")}
    n = metrics["nominal"]
    manifest = read("manifest.json")
    analytical = read("analytical.json")
    d = analytical["design"]
    sense = analytical["sensing"]
    results = {r["requirement_id"]: r for r in manifest}
    replay = read("replays.json")
    dq = next(row for row in replay if row["name"] == "overload")
    figure = lambda name, height: Image(str(EVIDENCE / name), width=492, height=height)  # noqa: E731
    story = []

    def section(title, *content):
        if story:
            story.append(PageBreak())
        story.append(para(title, "heading"))
        story.extend(para(p) if isinstance(p, str) else p for p in content)

    story.extend(
        [
            para("TECHNICAL APPLICATION NOTE  /  DESIGN REVISION 0.1", "kicker"),
            para("PowerSense", "title"),
            para("A 5 V sensor-node power supply with mixed-signal diagnostics", "heading"),
            para(
                "A nominal 12 V DC source powers an industrial sensor node. Load steps, source "
                "disturbances and bad telemetry can each appear as an intermittent reset. PowerSense "
                "pairs a synchronous buck reference circuit with independent monitoring power, four "
                "electrical telemetry channels and deterministic C++ diagnostics."
            ),
            para("Abstract", "heading"),
            para(
                f"The generic ngspice model produced {n['output_mean_v']:.3f} V and "
                f"{n['ripple_vpp'] * 1000:.2f} mVpp at nominal conditions. The analytical efficiency "
                f"estimate is {100 * d['efficiency']:.2f}%. A desktop replay confirmed a "
                f"{dq['latency_ms']} ms recognition time for persistent overload after the signal "
                "first entered the observable data stream. An uncalibrated current budget exceeds "
                "2% at 100 mA. The prototype and physical performance remain open for validation."
            ),
            Spacer(1, 15),
            table(
                [
                    ["Audience", "Scope"],
                    ["Applications engineers", "Component selection, sizing and evidence"],
                    ["Embedded reviewers", "Acquisition budget, fault rules and replay"],
                    ["Bench engineers", "Layout risks, test points and bring-up plan"],
                ],
                [170, 322],
            ),
        ]
    )
    section(
        "1. Customer requirements",
        "Measure at the protected input plane and at the customer load terminal. The converter "
        "feedback regulates the pre-shunt rail. This avoids putting the current amplifier and "
        "load harness inside the control loop. The load shunt produces a small, predictable DC drop.",
        table(
            [["ID", "Requirement", "Actual evidence"]]
            + [[r["requirement_id"], r["target"], r["actual"]] for r in manifest[:7]],
            [64, 169, 259],
        ),
        "DC corners use 9, 12 and 16 V, each crossed with 0, 0.25, 1 and 2 A in the forced-PWM "
        "fixture. Ripple uses a bounded window at the nominal point. The thermal threshold is "
        "a design configuration. A physical board check requires verified instrumentation.",
    )
    section(
        "2. Device and power-domain selection",
        "LMR33630ADDA follows TI's 400 kHz, 5 V example. It offers 3 A nominal output capability "
        "and integrates both switches. TPS54202 saves assembly area but has a 2 A rating. "
        "TPS54331 uses an external catch diode and loop components. Both alternatives are useful "
        "when board, cost or tuning constraints change.",
        table(
            [
                ["Domain", "Implementation"],
                ["5 V", "LMR33630ADDA, 8.2 uH, four 22 uF capacitors"],
                ["3.3 V", "TPS7A1601, 178 k / 100 k feedback, separate enable path"],
                ["Sensing", "Dual INA190A2, TLV9062, ADS1115 and TMP117"],
                ["Control", "Manual buck enable, MSPM0 harness, host-executed C++"],
            ],
            [120, 372],
        ),
        "The INA190A2 supplies 50 V/V and low input offset for steady DC shunts. INA240 has "
        "higher bandwidth and PWM common-mode rejection, which is valuable for switching shunts. "
        "The independent LDO remains enabled while the protected input is present.",
    )
    section(
        "3. Power stage design",
        f"The nominal duty increases from {100 * d['ideal_duty']:.2f}% ideal to "
        f"{100 * d['nonideal_duty']:.2f}% with average switch and winding drops. "
        f"At 2 A, the 20 milliohm load shunt drops 40 mV. The nominal predicted peak is "
        f"{d['peak_a']:.2f} A and ripple current is {d['inductor_ripple_a']:.3f} App.",
        "Balance on- and off-state inductor voltages over a period. D = (Vrail + I(RL + RLS))"
        " / (Vin - I(RHS - RLS)). The ripple equation combines the capacitor term deltaI/(8fC) "
        "with deltaI x ESR. Confirm effective capacitance and output capacitor qualification.",
        table(
            [
                ["Loss quantity", "Nominal calculation"],
                ["FET conduction", f"{d['fet_w']:.3f} W"],
                ["Switching overlap", f"{d['switching_w']:.3f} W"],
                ["Inductor winding", f"{d['inductor_copper_w']:.3f} W"],
                ["Output shunt + housekeeping", f"{d['shunt_w'] + d['housekeeping_w']:.3f} W"],
                ["Other design allowance", f"{d['other_w']:.3f} W"],
            ],
            [250, 242],
        ),
        "Efficiency includes a 25 mA housekeeping allowance and assumed switching edge time. "
        "Input shunt, jack protection, PCB copper, component drift and connector parasitics "
        "should be included in a physical budget. Junction estimates use stated assumed thermal resistance.",
    )
    section(
        "4. Signal conditioning and ADC timing",
        "The input divider 53.6 k / 10 k gives 2.516 V at 16 V. The output divider 15 k / "
        "12.1 k gives 2.277 V at 5.10 V. Unity-gain TLV9062 followers isolate these dividers from "
        "ADC source loading. A 1 k series resistor and 10 uF effective capacitance at each channel "
        "give an assumed 15.9 Hz pole and roughly 46 ms to settle to 1%.",
        "INA190A2 and the 20 milliohm shunt give 1 V/A. Two shunts measure input and output "
        "current. Signal clipping, Kelvin routing, ADC rail headroom and ground integrity all "
        "remain necessary checks. Zero-load current is outside the specified ±2% range.",
        f"The ADS1115 ±4.096 V setting gives 125 uV/code. Four sequential conversions at 860 SPS "
        f"nominal, with the 10% slow-rate allowance and I2C overhead, give "
        f"{sense['frame_budget_ms']:.2f} ms per 10 ms frame. The 3.3 V rail sets the allowed input "
        "headroom. TMP117 samples separately, configured for a 125 ms cadence.",
        "Use a high-bandwidth measurement path for switching ripple. The low-frequency ADC "
        "reports power and regulation trends. During transitions, multiplexed samples are time-skewed, "
        "so instantaneous input/output power estimates are approximate.",
    )
    section(
        "5. Switching simulation",
        f"{n['tool_version']} executes a generic voltage-mode PI fixture with synchronous switches, "
        "inductor DCR, capacitor ESR, a differential load shunt and analog RC proxies. It models "
        "a generic design rather than the LMR33630's internal loop. The no-load fixture keeps "
        "forced PWM and does not establish PFM performance.",
        figure("switching.png", 177),
        para(
            "Figure 1. Behavioural simulation. Startup and stepped load, followed by the raw switching window.",
            "caption",
        ),
        f"The 0.25-to-2 A step reached {metrics['load-step']['step_min_v']:.3f} V. "
        "An output reset threshold could be crossed even though steady-state criteria pass. "
        "Device-specific stability, overload and short-circuit protection require reviewed vendor "
        "model coverage and physical testing.",
    )
    section(
        "6. Tolerance and measurement uncertainty",
        "The seeded analytical study uses 4,096 independent draws from bounded uniform priors. "
        "This assumption represents exploration over known bounds, without inferring actual part "
        "distributions or manufacturing yield. Worst-case arithmetic and rank sensitivity complement "
        "the simulated nominal results.",
        figure("tolerances.png", 172),
        para("Figure 2. Analytical loaded terminal distribution and ripple sensitivity.", "caption"),
        "Reference tolerance dominates the terminal distribution in the design study. Capacitance, "
        "inductance and ESR shape ripple, while current offset is influential near 100 mA. "
        "The 2.087% budget misses the low-current accuracy target. A two-point synthetic fit "
        "demonstrates calibration mechanics. Evaluate holdouts, meter uncertainty and drift on hardware.",
    )
    section(
        "7. Firmware, troubleshooting and layout",
        "Three persistent electrical frames can set a latch. Four good observations in a row after "
        "a fault still leave the device latched. After at least five healthy frames, acknowledgement "
        "enables controlled recovery. The moving average and EWMA are monitoring outputs. "
        "A 35 ms timeout path catches missing frames.",
        table(
            [
                ["Symptom", "First discriminating measurement"],
                ["Load resets", "Capture TP1, TP3 and load current"],
                ["Wrong current", "Compare AIN2 and reference shunt measurement"],
                ["Local heating", "Check input-output power and package temperatures"],
                ["Bad sensor data", "Verify addresses, pull-ups and raw timestamps"],
            ],
            [155, 337],
        ),
        "Keep input bypass close to VIN and PGND, the switching loop short and the B.Cu ground "
        "return continuous. Route feedback away from SW and take Kelvin sense at both shunts. "
        "Cross-check wettable pad dimensions, thermal vias and test-point access before fabrication.",
        "Separate actual converter protection from the desktop supervisory state. The manual "
        "enable jumper owns main-rail shutdown.",
    )
    section(
        "8. Verification, limitations and references",
        table(
            [["Requirement", "Result", "Scope"]]
            + [[k, v["status"], v["category"]] for k, v in results.items()],
            [90, 86, 316],
        ),
        "The preliminary PCB is unmanufactured. Physical calibration, EMC, thermal correlation, MCU "
        "target timing, hardware protection and lab validation remain open. Review the manifest "
        "and schematic/board reports before presenting portfolio claims.",
        para(
            "References: TI LMR33630 SNVSAN3F, INA190 SBOS863D, TLV9062 SBOS839N, ADS1115 SBAS444E, "
            "TMP117 SNOSD82D and TPS7A16 SBVS171F. See the datasheet register for direct sources.",
            "caption",
        ),
        para("PowerSense is independent and unaffiliated with Texas Instruments.", "caption"),
    )
    book(OUT / "powersense-application-note.pdf", story, "PowerSense Technical Application Note")

    executive = [
        para("EXECUTIVE SUMMARY", "kicker"),
        para("PowerSense", "title"),
        para(
            "Industrial sensor nodes need stable low-voltage power. A reset event often leaves "
            "the support team with limited evidence about the source, load and sensor health."
        ),
        para(
            "PowerSense combines a 12 V nominal to 5 V converter design, independent monitoring "
            "power, current and voltage sensing and reproducible browser diagnostics."
        ),
        table(
            [
                ["Evidence", "Result"],
                ["Behavioural simulation", results["PWR-01"]["actual"]],
                ["Behavioural simulation", results["PWR-03"]["actual"]],
                ["Analytical estimate", results["PWR-04"]["actual"]],
                ["Deterministic host replay", f"{dq['latency_ms']} ms persistent overload recognition"],
                ["Open design target", results["SNS-02"]["actual"]],
            ],
            [188, 304],
        ),
        Spacer(1, 14),
        para(
            "The workbench helps a reviewer reproduce symptoms and ask for better bench evidence. "
            "Completion requires layout review, hardware prototype tests, target timing and "
            "measurement uncertainty. The project is independent and unaffiliated with Texas Instruments."
        ),
    ]
    book(OUT / "powersense-executive-summary.pdf", executive, "PowerSense Executive Summary")


if __name__ == "__main__":
    main()
