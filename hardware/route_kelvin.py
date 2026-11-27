"""Rework the three current-sense taps that the autorouter joined away from their shunts."""
from pathlib import Path

import pcbnew as pcb

path = Path(__file__).resolve().parent / "kicad/powersense.kicad_pcb"
board = pcb.LoadBoard(str(path))


def nearest_xy(vector):
    return tuple(round(pcb.ToMM(value), 3) for value in (vector.x, vector.y))


def point(xy):
    return pcb.VECTOR2I(*(pcb.FromMM(value) for value in xy))


def segment(net, layer, start, end):
    trace = pcb.PCB_TRACK(board)
    trace.SetNet(net)
    trace.SetWidth(pcb.FromMM(.25))
    trace.SetLayer(layer)
    trace.SetStart(start)
    trace.SetEnd(end)
    board.Add(trace)


def via(net, xy):
    hole = pcb.PCB_VIA(board)
    hole.SetNet(net)
    hole.SetDrill(pcb.FromMM(.30))
    hole.SetWidth(pcb.FromMM(.60))
    hole.SetPosition(xy)
    board.Add(hole)


def find_trace(net, a, b):
    return next(track for track in board.GetTracks() if not isinstance(track, pcb.PCB_VIA)
                and track.GetNetname() == net
                and {nearest_xy(track.GetStart()), nearest_xy(track.GetEnd())} == {a, b})


def reroute(net_name, old_segments, join_xy, pad_xy, launch_xy, bottom_path, front_join=None):
    existing = [find_trace(net_name, *ends) for ends in old_segments]
    net = existing[0].GetNet()
    old = next(track for track in existing if join_xy in
               (nearest_xy(track.GetStart()), nearest_xy(track.GetEnd())))
    join = old.GetStart() if nearest_xy(old.GetStart()) == join_xy else old.GetEnd()
    for track in existing:
        board.Remove(track)
    launch = point(launch_xy)
    segment(net, pcb.F_Cu, point(pad_xy), launch)
    via(net, launch)
    landing = join if front_join is None else point(front_join[0])
    if front_join is not None:
        via(net, landing)
        front_points = [*map(point, front_join), join]
        for start, end in zip(front_points, front_points[1:]):
            segment(net, pcb.F_Cu, start, end)
    path_points = [launch, *map(point, bottom_path), landing]
    for start, end in zip(path_points, path_points[1:]):
        segment(net, pcb.B_Cu, start, end)


reroute("/OUT_5V", [((80.0, 13.0), (75.647, 17.353))], (75.647, 17.353),
        (73.78, 13.0), (73.78, 14.8), [(73.78, 15.486)])
reroute("/REG_5V", [((73.528, 28.172), (56.928, 28.172)),
                  ((56.928, 28.172), (54.55, 25.794))], (73.528, 28.172),
        (68.22, 13.0), (68.22, 15.0), [], [(68.22, 23.0), (68.22, 28.172)])
reroute("/VIN_BUCK", [((35.0, 23.0), (35.0, 30.203))], (35.0, 30.203),
        (38.78, 13.0), (38.78, 11.2), [(36.28, 13.7), (36.28, 28.923)])
# Bridge the existing enable feed on the front layer without touching its copper.
vin_segment = find_trace("/VIN_BUCK", (36.28, 13.7), (36.28, 28.923))
vin_net = vin_segment.GetNet()
board.Remove(vin_segment)
bridge = [(36.28, 13.7), (36.31, 21.2), (36.31, 24.7), (36.28, 28.923)]
for xy in bridge[1:3]:
    via(vin_net, point(xy))
for i, (start, end) in enumerate(zip(bridge, bridge[1:])):
    segment(vin_net, pcb.F_Cu if i == 1 else pcb.B_Cu, point(start), point(end))

# Give housekeeping and the input divider their own protected-plane power branch.
# Without this correction the narrow R2 Kelvin trace would also carry LDO current.
shared = find_trace("/VIN_PROTECTED", (33.836, 30.499), (33.836, 34.763))
net = shared.GetNet()
old_end = shared.GetEnd() if nearest_xy(shared.GetEnd()) == (33.836, 34.763) else shared.GetStart()
board.Remove(shared)
start = point((30.2, 15.1))
end = point((30.6, 35.03))
via(net, start)
via(net, end)
segment(net, pcb.F_Cu, point((30.2, 13)), start)
segment(net, pcb.F_Cu, end, old_end)
route = [start, point((28.5, 16.8)), point((28.5, 32.93)), end]
for a, b in zip(route, route[1:]):
    segment(net, pcb.B_Cu, a, b)

pcb.SaveBoard(str(path), board)
