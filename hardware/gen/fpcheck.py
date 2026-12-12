"""Run with KiCad's python: every footprint pad must map to a symbol pin and every connected pin to a pad."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew, design as D
KI = r'C:/Program Files/KiCad/10.0/share/kicad/footprints'
HW = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
def load(fp):
    lib, name = fp.split(':')
    path = os.path.join(HW, 'lib', 'SolaceMini.pretty') if lib == 'SolaceMini' else os.path.join(KI, lib + '.pretty')
    return pcbnew.FootprintLoad(path, name)
bad = 0
cache = {}
for ref, p in D.PARTS.items():
    if p.fp not in cache:
        cache[p.fp] = load(p.fp)
    f = cache[p.fp]
    if f is None:
        print(ref, 'MISSING FOOTPRINT', p.fp); bad += 1; continue
    pads = {pd.GetNumber() for pd in f.Pads() if pd.GetNumber()}
    pins = {n for n, net in p.conn.items()}
    if pads - pins or {n for n, net in p.conn.items() if net} - pads:
        print(ref, p.fp, 'pads-not-pins', sorted(pads - pins), 'pins-not-pads', sorted(pins - pads)); bad += 1
# pin-1 / rotation order check for ICs: numeric pads should go counter-clockwise (top view)
for fp in sorted(cache):
    f = cache[fp]
    num = [(int(pd.GetNumber()), pd.GetPosition()) for pd in f.Pads() if pd.GetNumber().isdigit()]
    if len(num) < 6 or 'Connector' in fp or 'TF-01A' in fp or 'PJ-342' in fp or 'PEC12R' in fp or 'Switch' in fp:
        continue
    cx = sum(p.x for _, p in num) / len(num); cy = sum(p.y for _, p in num) / len(num)
    peri = sorted([(n, p) for n, p in num if math.hypot(p.x - cx, p.y - cy) > pcbnew.FromMM(0.3)])
    ang = [math.atan2(-(p.y - cy), p.x - cx) for n, p in peri]   # y up
    d = [((ang[i + 1] - ang[i] + math.pi) % (2 * math.pi)) - math.pi for i in range(len(ang) - 1)]
    ccw = sum(1 for x in d if x > 0); cw = sum(1 for x in d if x < 0)
    print(f'{fp:60} pads={len(num):3} ccw={ccw} cw={cw} {"OK" if ccw >= cw else "CHECK ORDER"}')
print('footprint/pin mismatches:', bad)
