"""Generate the initial KiCad schematic, BOM and (with pcbnew) placement and key power traces."""
import csv
import json
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

HERE = Path(__file__).resolve().parent
KICAD = HERE / "kicad"
PARTS = json.loads((HERE / "design.json").read_text(encoding="utf-8"))
BOARD_PREFIX = "PowerSense"
GROUPS = ["Power stage", "Switching support", "Housekeeping", "Sensing", "Acquisition", "Test points"]


def uid(key):
    return str(uuid5(NAMESPACE_URL, "powersense:" + key))


def quoted(value):
    return json.dumps(str(value), ensure_ascii=False)


def atom(key, value):
    return f"({key} {quoted(value)})"


def pos(x, y):
    return f"{x:.4f} {y:.4f}"


def text_effect(size=1, justification="", hide=False):
    return (f"(effects (font (size {size} {size}))"
            f"{' (justify ' + justification + ')' if justification else ''}{' (hide yes)' if hide else ''})")


def property_field(key, value, x, y, hide=False):
    return f'(property {quoted(key)} {quoted(value)} (at {pos(x,y)} 0) {text_effect(1, hide=hide)})'


def pin_places(pins):
    # Keep numerical sequence and allocate a side per half.
    left = (len(pins) + 1) // 2
    right = len(pins) - left
    return [(pin, -11.43 if i < left else 11.43,
             ((left - 1) / 2 - i) * 2.54 if i < left else ((right - 1) / 2 - (i - left)) * 2.54,
             0 if i < left else 180) for i, pin in enumerate(pins)]


def symbol_defs(part):
    ref = part["ref"]
    pins = part["pins"]
    height = max(3.81, ((len(pins) + 1) // 2 + 1) * 1.27)
    # For the 10-pin parts, pin grid stays on half-pitch to match the PCB net identifiers.
    body = f'(rectangle (start -8.89 {height:.3f}) (end 8.89 {-height:.3f}) (stroke (width 0.254) (type default)) (fill (type background)))'
    prefix = "".join(filter(str.isalpha, ref))
    fields = property_field("Reference", prefix, 0, height + 1.3) + property_field("Value", part["val"], 0, height + 2.7)
    fields += property_field("Footprint", "PowerSense:" + part["foot"], 0, 0, True)
    functions = []
    for (num, name, _, mode), x, y, angle in pin_places(pins):
        functions.append(f'(pin {mode} line (at {pos(x,y)} {angle}) (length 2.54)'
                         f'(name {quoted(name)} {text_effect(.87)}) (number {quoted(num)} {text_effect(.76)}))')
    return f'(symbol "PowerSense:{ref}" (pin_names (offset 0.7)) (exclude_from_sim no) (in_bom yes) (on_board yes) {fields} (symbol "{ref}_0_1" {body}) (symbol "{ref}_1_1" {" ".join(functions)}))'


def make_schematic():
    root = uid("schematic")
    flags = [{"ref": "#FLG01", "val": "PWR_FLAG", "foot": "",
              "pins": [["1", "PWR", net, "power_out"]], "group": 5}
             for net in ["GND", "VIN_PROTECTED", "VIN_BUCK"]]
    for index, flag in enumerate(flags, start=1):
        flag["ref"] = f"FLG{index}"
    parts = sorted(PARTS, key=lambda p: p["group"]) + flags
    lines = ['(kicad_sch (version 20250114) (generator "powersense")', f'(uuid "{root}")',
             '(paper "A3") (title_block (title "PowerSense - unmanufactured engineering prototype") (rev "0.1"))',
             '(lib_symbols', *(symbol_defs(p) for p in parts), ')']
    notes = [
        "POWERSENSE   LOW-VOLTAGE DC DIAGNOSTIC PROTOTYPE   /   SHARED NET NAMES CONNECT PINS",
        "TP1  9-16 V protected     TP2  5.016 V nominal     TP3  ~4.976 V at 2 A     TP4  3.3 V     TP5  SW     TP6  GND",
        "Close JP1 to enable conversion. Housekeeping stays powered with protected input present.",
        "Use short paired Kelvin routes at R1/R2. Check V3V3, bus capacitance and MCU power ownership before bring-up.",
    ]
    for index, note in enumerate(notes):
        lines.append(f'(text {quoted(note)} (at 11 {15 + 3.8*index:.2f} 0) {text_effect(1.5 if index == 0 else 1.05, "left")} (uuid "{uid("note"+str(index))}"))')
    for index, part in enumerate(parts):
        ref = part["ref"]
        flag = ref.startswith("FLG")
        ref_visible = "#" + ref if flag else ref
        x, y = 27.94 + (index % 8) * 48.26, 40.64 + (index // 8) * 31.75
        fields = property_field("Reference", ref_visible, x, y-10.3)
        fields += property_field("Value", part["val"], x, y-8.7)
        fields += property_field("Footprint", "" if flag else "PowerSense:" + part["foot"], x, y, True)
        pins = " ".join(f'(pin "{p[0]}" (uuid "{uid(ref+"."+p[0])}"))' for p in part["pins"])
        lines.append(f'(symbol (lib_id "PowerSense:{ref}") (at {pos(x,y)} 0) (unit 1) '
                     f'(exclude_from_sim no) (in_bom {"no" if flag else "yes"}) (on_board {"no" if flag else "yes"}) '
                     f'(dnp no) (uuid "{uid(ref)}") {fields} {pins} '
                     f'(instances (project "powersense" (path "/{root}" (reference "{ref_visible}") (unit 1)))))')
        for (num, _, net, _), dx, dy, _ in pin_places(part["pins"]):
            px, py = x + dx, y - dy
            if net is None:
                lines.append(f'(no_connect (at {pos(px,py)}) (uuid "{uid(ref+num+"nc")}"))')
                continue
            lx = px + (2.54 if dx > 0 else -2.54)
            lines.append(f'(wire (pts (xy {pos(px,py)}) (xy {pos(lx,py)})) (stroke (width 0) (type default)) (uuid "{uid(ref+num+"wire")}"))')
            lines.append(f'(label "{net}" (at {pos(lx,py)} 0) {text_effect(.89,"left bottom")} (uuid "{uid(ref+num+"label")}"))')
    library = [symbol_defs(p).replace('"PowerSense:', '"', 1) for p in parts]
    (KICAD / "PowerSense.kicad_sym").write_text(
        '(kicad_symbol_lib (version 20241209) (generator "powersense")\n' + "\n".join(library) + "\n)\n",
        encoding="utf-8")
    (KICAD / "powersense.kicad_sch").write_text("\n".join(lines) + "\n)\n", encoding="utf-8")


def make_bom():
    with (HERE / "bom.csv").open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["reference", "value_or_candidate_mpn", "footprint", "section", "procurement_notes"])
        for p in PARTS:
            writer.writerow([p["ref"], p["val"], p["foot"], GROUPS[p["group"]], p["notes"]])


def pkg(count, pitch, x, w, h):
    per = count // 2
    return [(-x, (i-(per-1)/2)*pitch, w, h) for i in range(per)] + [
        (x, ((per-1)/2-i)*pitch, w, h) for i in range(per)]


def two(x, width, height):
    return [(-x, 0, width, height), (x, 0, width, height)]


SHAPES = {
    "0603": two(.76, .9, .9), "0805": two(.95, 1.1, 1.35), "1206": two(1.45, 1.4, 1.8),
    "1210": two(1.45, 1.4, 2.6), "2512": two(2.78, 1.95, 3.25), "2410": two(2.9, 1.9, 2.8),
    "smb": two(2.20, 1.85, 2.30), "ind8": two(3.25, 3.8, 4.3),
    "dda": pkg(8, 1.27, 2.7, 1.55, .6) + [(0, 0, 2.6, 3.1)],
    "dgn": pkg(8, .65, 2.15, 1.1, .43) + [(0, 0, 1.7, 1.8)],
    "dgs": pkg(10, .5, 2.15, 1.1, .29), "sc70": pkg(6, .65, 1.05, .8, .39),
    "soic": pkg(8, 1.27, 2.7, 1.55, .6),
    "drv": pkg(6, .65, .91, .60, .32) + [(0, 0, .66, 1.45)],
    "header2": [(0, 0, 1.7, 1.7), (2.54, 0, 1.7, 1.7)],
    "header6": [(2.54 * (i % 2), 2.54 * (i // 2), 1.7, 1.7) for i in range(6)],
    "term": [(0, 0, 2.65, 2.65), (0, 5.08, 2.65, 2.65)], "tp": [(0, 0, 1.55, 1.55)],
}


def make_board():
    import pcbnew as pcb

    board = pcb.BOARD()
    mm = pcb.FromMM
    def vec(x, y):
        return pcb.VECTOR2I(mm(x), mm(y))
    nets = {}
    for name in sorted({pin[2] for part in PARTS for pin in part["pins"] if pin[2]}):
        net = pcb.NETINFO_ITEM(board, "/" + name)
        board.Add(net)
        nets[name] = net
    positions = {}
    library = KICAD / "PowerSense.pretty"
    library.mkdir(exist_ok=True)
    saved = set()
    for p in PARTS:
        fp = pcb.FOOTPRINT(board)
        fp.SetReference(p["ref"])
        fp.SetValue(p["val"])
        fp.SetFPID(pcb.LIB_ID("PowerSense", p["foot"]))
        fp.SetPosition(vec(p["x"], p["y"]))
        fp.Value().SetVisible(False)
        fp.Reference().SetTextSize(vec(.8, .8))
        fp.Reference().SetTextThickness(mm(.12))
        footprint = p["foot"]
        smd = footprint not in {"header2", "header6", "term"}
        fp.SetAttributes(pcb.FP_SMD if smd else pcb.FP_THROUGH_HOLE)
        for (dx, dy, width, height), (number, _, net, _) in zip(SHAPES[footprint], p["pins"], strict=True):
            pad = pcb.PAD(fp)
            pad.SetNumber(number)
            pad.SetPosition(vec(p["x"] + dx, p["y"] + dy))
            pad.SetSize(vec(width, height))
            pad.SetShape(pcb.PAD_SHAPE_ROUNDRECT if smd else pcb.PAD_SHAPE_CIRCLE)
            if smd:
                pad.SetAttribute(pcb.PAD_ATTRIB_SMD)
                pad.SetLayerSet(pcb.PAD.SMDMask())
            else:
                drill = 1.2 if footprint == "term" else 1
                pad.SetDrillSize(vec(drill, drill))
                pad.SetAttribute(pcb.PAD_ATTRIB_PTH)
                pad.SetLayerSet(pcb.PAD.PTHMask())
            if net:
                pad.SetNet(nets[net])
            fp.Add(pad)

        outline = pcb.PCB_SHAPE(fp)
        outline.SetShape(pcb.SHAPE_T_RECT)
        outline.SetStart(vec(p["x"] + min(x-w/2 for x,_,w,_ in SHAPES[footprint])-.2,
                             p["y"] + min(y-h/2 for _,y,_,h in SHAPES[footprint])-.2))
        outline.SetEnd(vec(p["x"] + max(x+w/2 for x,_,w,_ in SHAPES[footprint])+.2,
                           p["y"] + max(y+h/2 for _,y,_,h in SHAPES[footprint])+.2))
        outline.SetWidth(mm(.05))
        outline.SetLayer(pcb.F_CrtYd)
        fp.Add(outline)
        fp.Reference().SetPosition(vec(p["x"], p["y"] - max(abs(y)+h/2 for _,y,_,h in SHAPES[footprint]) - .65))
        if footprint not in saved:
            template_fp = pcb.FOOTPRINT(fp)
            template_fp.SetFPID(pcb.LIB_ID("", footprint))
            template_fp.SetReference("REF**")
            template_fp.SetValue(footprint)
            template_fp.SetPosition(vec(0, 0))
            for pad in template_fp.Pads():
                pad.SetNetCode(0)
            pcb.PCB_IO_KICAD_SEXPR().FootprintSave(str(library), template_fp)
            saved.add(footprint)
        if p["ref"] in {"D1", "C2"}:
            fp.SetOrientationDegrees(180)
            fp.Reference().SetTextAngle(pcb.EDA_ANGLE(0, pcb.DEGREES_T))
        for pad in fp.Pads():
            xy = pad.GetPosition()
            name = pad.GetNetname().lstrip("/") if pad.GetNetCode() else None
            positions[(p["ref"], pad.GetNumber())] = ((pcb.ToMM(xy.x), pcb.ToMM(xy.y)), name)
        board.Add(fp)
    edge = pcb.PCB_SHAPE(board)
    edge.SetShape(pcb.SHAPE_T_RECT)
    edge.SetStart(vec(8, 6))
    edge.SetEnd(vec(84, 55))
    edge.SetLayer(pcb.Edge_Cuts)
    edge.SetWidth(mm(.05))
    board.Add(edge)

    def route(a, b, width, *via_points):
        start, net = positions[a]
        end, target_net = positions[b]
        if net != target_net:
            raise ValueError(f"Route {a} to {b} crosses net identities")
        path = [start, *via_points, end]
        for first, second in zip(path, path[1:]):
            segment = pcb.PCB_TRACK(board)
            segment.SetStart(vec(*first))
            segment.SetEnd(vec(*second))
            segment.SetWidth(mm(width))
            segment.SetLayer(pcb.F_Cu)
            segment.SetNet(nets[net])
            board.Add(segment)

    for a, b, width, mid in [
        (("J1","1"),("F1","1"),1.0,[]), (("F1","2"),("D1","2"),.8,[]),
        (("D1","1"),("R2","1"),.8,[]),
        (("R2","2"),("C1","1"),.7,[(38.78,14.10),(36.55,14.10)]),
        (("C1","1"),("C2","1"),.55,[(36.55,14.1),(40.36,14.1)]),
        (("C2","1"),("U1","2"),.45,[]),
        (("U1","8"),("C3","1"),.26,[]), (("U1","8"),("L1","1"),.56,[(51.5,17.095)]),
        (("L1","2"),("R1","1"),1.0,[]), (("R1","2"),("J2","1"),1.0,[]),
        (("J2","1"),("TP3","1"),.35,[]),
    ]:
        route(a, b, width, *mid)

    for x, y in [(44.5,18.6),(45.5,19.4)]:
        via = pcb.PCB_VIA(board)
        via.SetPosition(vec(x,y))
        via.SetWidth(mm(.60))
        via.SetDrill(mm(.30))
        via.SetNet(nets["GND"])
        board.Add(via)

    zone = pcb.ZONE(board)
    zone.SetLayer(pcb.B_Cu)
    zone.SetNet(nets["GND"])
    zone.SetLocalClearance(mm(.24))
    zone.SetThermalReliefGap(mm(.30))
    zone.SetThermalReliefSpokeWidth(mm(.35))
    poly = zone.Outline()
    poly.NewOutline()
    for pt in [(8.4,6.4),(83.6,6.4),(83.6,54.6),(8.4,54.6)]:
        xy = vec(*pt)
        poly.Append(xy.x,xy.y)
    board.Add(zone)
    label = pcb.PCB_TEXT(board)
    label.SetText("POWERSENSE / PROTOTYPE")
    label.SetPosition(vec(26, 48))
    label.SetTextSize(vec(1.3,1.3))
    label.SetTextThickness(mm(.18))
    label.SetLayer(pcb.F_SilkS)
    board.Add(label)
    pcb.SaveBoard(str(KICAD / "powersense.kicad_pcb"), board)
    if "--dsn" in sys.argv:
        pcb.ExportSpecctraDSN(board, str(HERE.parent / "build/powersense.dsn"))


if __name__ == "__main__":
    import sys

    make_schematic()
    make_bom()
    if "--board" in sys.argv:
        make_board()
