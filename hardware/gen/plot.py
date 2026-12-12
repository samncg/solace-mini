"""Plot geometry.json (from gen_pcb.py) as front and back panels. Run with a python that has matplotlib."""
import json, sys, os, colorsys, hashlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(HERE, 'geometry.json')))
x0, x1, y0, y1 = g['outline']
ylo = float(sys.argv[1]) if len(sys.argv) > 1 else y0 - 1
yhi = float(sys.argv[2]) if len(sys.argv) > 2 else y1 + 1
out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(HERE, 'plot.png')
LC = {'F.Cu': '#d62728', 'B.Cu': '#1f77b4', 'In1.Cu': '#2ca02c', 'In2.Cu': '#9467bd'}


def ncol(n):
    if n in ('GND', ''):
        return '#999999'
    h = int(hashlib.md5(n.encode()).hexdigest()[:6], 16) / 0xffffff
    return colorsys.hsv_to_rgb(h, 0.55, 0.85)


sides = os.environ.get('PSIDE', 'FB')
scale = float(os.environ.get('PSCALE', '0.55'))
vx0 = float(os.environ.get('PX0', x0 - 1)); vx1 = float(os.environ.get('PX1', x1 + 1))
fig, axes = plt.subplots(1, len(sides), figsize=(len(sides) * (vx1 - vx0) * scale, (yhi - ylo) * scale), squeeze=False)
PPU = scale * 72 * 0.86   # points per mm, roughly (axes fill ~86 % of the figure)
axes = axes[0]
for ax, side in zip(axes, sides):
    ax.set_title('FRONT (display side)' if side == 'F' else 'BACK (battery side), seen from the front')
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec='k', lw=1.5))
    for f in g['fps']:
        if f['side'] == side and f['cy']:
            (a, b), (c, d) = f['cy']
            ax.add_patch(Rectangle((a, b), c - a, d - b, fill=False, ec='#444', lw=0.6, ls='--'))
            ax.text(f['pos'][0], f['pos'][1], f['ref'], fontsize=8, ha='center', va='center', color='k', weight='bold', zorder=9)
    for p in g['pads']:
        if p['side'] not in (side, 'T'):
            continue
        (a, b), (c, d) = p['bb']
        col = 'white' if p['npth'] else ncol(p['net'])
        ax.add_patch(Rectangle((a, b), c - a, d - b, fc=col, ec='k', lw=0.3, alpha=0.85, zorder=3))
        if p['net'] and p['net'] != 'GND' and (c - a) * (d - b) > 0.05:
            ax.text((a + c) / 2, (b + d) / 2, p['num'] + ':' + p['net'][:10], fontsize=float(os.environ.get('PFONT', '5')), ha='center', va='center', zorder=10, rotation=90 if (d - b) > (c - a) * 1.3 else 0)
    for t in g['tracks']:
        if (side == 'F' and t['layer'] == 'B.Cu') or (side == 'B' and t['layer'] == 'F.Cu'):
            continue
        ls = '-' if t['layer'] in ('F.Cu', 'B.Cu') else ':'
        ax.plot([t['a'][0], t['b'][0]], [t['a'][1], t['b'][1]], color=LC[t['layer']], lw=max(0.5, t['w'] * PPU), ls=ls, alpha=0.6, zorder=5, solid_capstyle='round')
    for v in g['vias']:
        ax.add_patch(Circle(v['pos'], v['d'] / 2, fc='#ffd700', ec='k', lw=0.3, zorder=6))
    ax.set_xlim(vx0, vx1)
    ax.set_ylim(ylo, yhi)
    ax.set_aspect('equal')
    ax.grid(True, lw=0.3, alpha=0.5)
    ax.set_xticks(range(int(vx0), int(vx1) + 1, 1))
    ax.set_yticks(range(int(ylo), int(yhi) + 1, 1))
    ax.tick_params(labelsize=7)
plt.tight_layout()
plt.savefig(out, dpi=100)
print(out)
