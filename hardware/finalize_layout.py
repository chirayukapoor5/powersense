"""Apply documented, deterministic post-route corrections to the imported KiCad session."""
from pathlib import Path
import sys

import pcbnew as pcb

from generate import PARTS, uid

root = Path(__file__).resolve().parent
path = root / "kicad/powersense.kicad_pcb"
board = pcb.LoadBoard(str(path))
if len(sys.argv) > 1 and not pcb.ImportSpecctraSES(board, sys.argv[1]):
    raise SystemExit("Specctra session import failed")


def point(x, y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


parts = {fp.GetReference(): fp for fp in board.GetFootprints()}
for ref, xy in {"J2": (81, 9), "C1": (35, 16), "TP6": (11.5, 23.5),
                "J3": (80, 46.2), "C12": (62.2, 36.2)}.items():
    parts[ref].Reference().SetPosition(point(*xy))

for pad in parts["J3"].Pads():
    if pad.GetNumber() == "2":
        pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)

# Preserve the original input hot-path width while clearing the adjacent C1 ground pad.
elbow = point(40.36, 14.1)
bend = point(40.86, 14.1)
approach = point(40.86, 17.16)
end = point(40.36, 18.3)
for track in list(board.GetTracks()):
    if isinstance(track, pcb.PCB_VIA) or track.GetNetname() != "/VIN_BUCK":
        continue
    endpoints = (track.GetStart(), track.GetEnd())
    if elbow not in endpoints:
        continue
    other = endpoints[1] if endpoints[0] == elbow else endpoints[0]
    if other == end:
        track.SetStart(approach)
        track.SetEnd(end)
        segment = pcb.PCB_TRACK(board)
        segment.SetStart(bend)
        segment.SetEnd(approach)
        segment.SetWidth(track.GetWidth())
        segment.SetLayer(track.GetLayer())
        segment.SetNet(track.GetNet())
        board.Add(segment)
    elif other == point(36.55, 14.1):
        track.SetStart(other)
        track.SetEnd(bend)
# Assign explicit schematic no-connect nets and component links for parity checks.
for part in PARTS:
    footprint = parts[part["ref"]]
    footprint.SetValue(part["val"])
    path_id = pcb.KIID_PATH()
    path_id.push_back(pcb.KIID(uid("schematic")))
    path_id.push_back(pcb.KIID(uid(part["ref"])))
    footprint.SetPath(path_id)
    pads = {pad.GetNumber(): pad for pad in footprint.Pads()}
    for number, name, net, _ in part["pins"]:
        if net is not None or pads[number].GetNetCode():
            continue
        pin = "" if name == number else f"-{name}"
        open_net = pcb.NETINFO_ITEM(board, f"unconnected-({part['ref']}{pin}-Pad{number})")
        board.Add(open_net)
        pads[number].SetNet(open_net)
pcb.SaveBoard(str(path), board)
