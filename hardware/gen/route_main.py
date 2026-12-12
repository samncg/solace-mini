"""Hand routing for the main board.  Every track and via is written out here; nothing is auto-routed.

Coordinates are case coordinates in mm (x across, + = USB/microSD wall; y up from the jack end).
Path tokens:  (x, y) point | 'REF.PAD' pad centre | 'F' 'B' '1' '2' = drop a via here and continue on
F.Cu / B.Cu / In1.Cu / In2.Cu.  Pad tokens are checked against the net, so a wrong pad fails the build."""
import pcbkit
import route_mid
import route_mcu
import route_top
import pcbnew

LAY = {'F': 'F', 'B': 'B', '1': 'In1', '2': 'In2'}
VIA = (0.45, 0.2)


class Router:
    def __init__(self, k):
        self.k = k
        self.n_tracks = 0

    def pt(self, tok, net):
        if isinstance(tok, tuple):
            return tok
        ref, num = tok.split('.', 1)
        which = 0
        if '#' in num:
            num, which = num.split('#'); which = int(which)
        ps = [p for p in self.k.fps[ref].Pads() if p.GetNumber() == num]
        assert ps, tok
        p = ps[which]
        assert p.GetNetname() == net, f'{tok} is on {p.GetNetname()}, not {net}'
        return tuple(round(v, 4) for v in self.k.C(p.GetPosition()))

    def w(self, net, layer, width, *toks):
        """A path; layer tokens drop a via at the current point."""
        cur = None; lay = layer
        for t in toks:
            if isinstance(t, str) and t in LAY:
                self.k.via(net, *cur, *VIA)
                lay = t
                continue
            p = self.pt(t, net)
            if cur is not None:
                self.k.track(net, LAY[lay], width, [cur, p]); self.n_tracks += 1
            cur = p
        return cur

    def via(self, net, x, y):
        self.k.via(net, x, y, *VIA)

    def tap(self, tok, dx, dy, width=0.25, layer=None):
        """Short stub from a pad to a via (for GND / supply pads into the planes)."""
        ref = tok.split('.')[0]
        f = self.k.fps[ref]
        side = layer or ('B' if f.GetLayer() == pcbnew.B_Cu else 'F')
        num = tok.split('.', 1)[1].split('#')[0]
        p = [q for q in f.Pads() if q.GetNumber() == num][0]
        net = p.GetNetname()
        a = self.pt(tok, net)
        b = (round(a[0] + dx, 4), round(a[1] + dy, 4))
        self.k.track(net, LAY[side], width, [a, b])
        self.k.via(net, *b, *VIA)


def route(k):
    r = Router(k)
    import route_audio
    route_audio.route(r)
    route_audio.route_ldo(r)
    route_audio.route_usb(r)
    route_mid.route(r)
    route_mcu.route(r)
    route_top.route(r)
    # GND stitching vias found by stitch.py (one per pour fragment that had no via of its own)
    import json, os
    sj = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stitch.json')
    for x, y in (json.load(open(sj)) if os.path.exists(sj) else []):
        r.via('GND', x, y)
    planes(k)
    route_mcu.planes(k)
    route_top.planes(k)
    # zones are filled by kicad-cli (drc --refill-zones --save-board); filling from python crashes in KiCad 10


BOARD = [(-11, 1.7), (11, 1.7), (11, 92), (-11, 92)]


def planes(k):
    k.zone('GND', 'In1', BOARD, priority=0, clearance=0.2, thermal=False, name='GND plane')
    k.zone('+3V3', 'In2', BOARD, priority=0, clearance=0.2, thermal=False, name='3V3 plane')
    # +2V2 pour on In2 under the audio corner (feeds the three LDOs); FB1 and R19 sit above it on +3V3
    k.zone('+2V2', 'In2', [(-11, 1.7), (11, 1.7), (11, 24.8), (3.0, 24.8), (3.0, 20.3), (-11, 20.3)],
           priority=1, clearance=0.2, thermal=False, name='2V2 pour')
