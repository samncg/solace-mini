"""Find GND pour fragments (F/B) that touch no GND via or plated hole, and propose one stitching via inside each.
Run with KiCad's python after drc.py has refilled and saved the board.  A proposed via sits where BOTH outer
layers are GND pour with margin, so it cannot come near another net on any outer layer (inner layers are planes).
Writes stitch.json: [[x, y], ...] in case coordinates; route_main adds those vias on the next build.
usage: stitch.py [extra_json_in]"""
import json, os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'main', 'solace_main.kicad_pcb')
OUT = os.path.join(HERE, 'stitch.json')
b = pcbnew.LoadBoard(PCB)
MM = 1e6
def C(x, y): return (x / MM - 111, 192 - y / MM)
def K(x, y): return pcbnew.VECTOR2I(int((x + 111) * MM), int((192 - y) * MM))

gnd = b.GetNetcodeFromNetname('GND')
fills = {}
for z in b.Zones():
    if z.GetNetCode() != gnd or z.GetIsRuleArea():
        continue
    for lay in (pcbnew.F_Cu, pcbnew.B_Cu):
        if z.IsOnLayer(lay):
            fills.setdefault(lay, []).append(z.GetFilledPolysList(lay))

holes = []      # GND items that join layers
for t in b.GetTracks():
    if t.GetClass() == 'PCB_VIA' and t.GetNetCode() == gnd:
        holes.append(t.GetPosition())
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetCode() == gnd and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            holes.append(p.GetPosition())


def in_poly(sp, i, pt, margin):
    ol = sp.Outline(i)
    if not ol.PointInside(pt) or _edge_dist(ol, pt) < margin * MM:
        return False
    for h in range(sp.HoleCount(i)):
        hc = sp.Hole(i, h)
        if hc.PointInside(pt) or _edge_dist(hc, pt) < margin * MM:
            return False
    return True


def inside(lay, pt, margin):
    return any(in_poly(sp, i, pt, margin) for sp in fills.get(lay, []) for i in range(sp.OutlineCount()))


def _edge_dist(chain, pt):
    best = 1e18
    n = chain.PointCount()
    for k in range(n):
        a, c = chain.CPoint(k), chain.CPoint((k + 1) % n)
        seg = pcbnew.SEG(a, c)
        best = min(best, seg.Distance(pt))
    return best


props = []
for lay, lst in fills.items():
    for sp in lst:
        for i in range(sp.OutlineCount()):
            ol = sp.Outline(i)
            if any(in_poly(sp, i, h, 0.0) for h in holes):
                continue
            # candidate grid inside the fragment
            bb = ol.BBox()
            best = None
            step = int(0.1 * MM)
            for x in range(bb.GetLeft(), bb.GetRight() + 1, step):
                for y in range(bb.GetTop(), bb.GetBottom() + 1, step):
                    pt = pcbnew.VECTOR2I(x, y)
                    if not in_poly(sp, i, pt, 0.30):
                        continue
                    d = _edge_dist(ol, pt)
                    other = pcbnew.B_Cu if lay == pcbnew.F_Cu else pcbnew.F_Cu
                    if not inside(other, pt, 0.30):
                        continue
                    if best is None or d > best[0]:
                        best = (d, pt)
            cx, cy = C(bb.Centre().x, bb.Centre().y)
            if best:
                x, y = C(best[1].x, best[1].y)
                props.append([round(x, 2), round(y, 2)])
                print('fragment on %s near (%.2f, %.2f): via at (%.2f, %.2f)' % (b.GetLayerName(lay), cx, cy, x, y))
            else:
                print('fragment on %s near (%.2f, %.2f) size %.2fx%.2f: NO SPOT' % (
                    b.GetLayerName(lay), cx, cy, bb.GetWidth() / MM, bb.GetHeight() / MM))
old = json.load(open(OUT)) if os.path.exists(OUT) else []
json.dump(old + props, open(OUT, 'w'))
print('total stitch vias', len(old + props))
