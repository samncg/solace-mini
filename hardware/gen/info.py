"""Quick look-ups on geometry.json (my own dump).  usage:
   info.py refs R1 U3 ...      pads and nets of parts
   info.py region y0 y1 [F|B]  parts in a y band
   info.py overlaps            courtyard overlaps per side, plus outline violations"""
import json, sys
g = json.load(open('geometry.json'))
fps = {f['ref']: f for f in g['fps']}
pads = {}
for p in g['pads']:
    pads.setdefault(p['ref'], []).append(p)
def show(r):
    f = fps[r]; (a, b), (c, d) = f['cy']
    print(f"{r:5s} {f['side']} pos({f['pos'][0]:.2f},{f['pos'][1]:.2f}) cy x{a:.2f}..{c:.2f} y{b:.2f}..{d:.2f}")
    for p in sorted(pads.get(r, []), key=lambda p: (len(p['num']), p['num'])):
        (x0, y0), (x1, y1) = p['bb']
        print(f"    {p['num']:>3s} {p['net'][:14]:14s} ({p['pos'][0]:6.2f},{p['pos'][1]:6.2f}) {x1-x0:.2f}x{y1-y0:.2f} {p['side']}")
cmd = sys.argv[1]
if cmd == 'refs':
    for r in sys.argv[2:]: show(r)
elif cmd == 'region':
    y0, y1 = float(sys.argv[2]), float(sys.argv[3]); s = sys.argv[4] if len(sys.argv) > 4 else 'FB'
    for r, f in sorted(fps.items(), key=lambda kv: -kv[1]['pos'][1]):
        if y0 <= f['pos'][1] <= y1 and f['side'] in s: show(r)
elif cmd == 'overlaps':
    L = list(fps.values()); n = 0
    for i, f in enumerate(L):
        (a, b), (c, d) = f['cy']
        if a < -11 + 0.0 or c > 11 or b < 1.7 or d > 92:
            if f['ref'] not in ('J1', 'J2', 'J3', 'SW1', 'SW2', 'SW3'): print('outside', f['ref'], f['cy'])
        for h in L[i + 1:]:
            if h['side'] != f['side']: continue
            (e, k), (m, q) = h['cy']
            ox = min(c, m) - max(a, e); oy = min(d, q) - max(b, k)
            if ox > 0.001 and oy > 0.001:
                print(f"overlap {f['ref']:5s} {h['ref']:5s} {ox:.2f}x{oy:.2f} at ({max(a,e):.1f},{max(b,k):.1f})"); n += 1
    print(n, 'overlaps')
elif cmd == 'nets':
    # every net with its pads, optionally filtered by substring
    flt = sys.argv[2] if len(sys.argv) > 2 else ''
    by = {}
    for p in g['pads']:
        if p['net'] and flt in p['net']: by.setdefault(p['net'], []).append(p)
    for n in sorted(by):
        if n.startswith('unconnected'): continue
        print(f"{n:14s}", ' '.join(f"{p['ref']}.{p['num']}{p['side']}({p['pos'][0]:.1f},{p['pos'][1]:.1f})" for p in by[n]))
