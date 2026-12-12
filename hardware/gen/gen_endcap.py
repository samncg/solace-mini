"""End-cap board: 20 x 16 mm, 2 layers, the push encoder SW4 on the top (knob) side and the wire-link pads J7
on the back (main-board) side.  Coordinates: x across the stick as on the main board, y = depth (z in the case
model, + = front / display side).  Hand routed; GND pours on both layers."""
import os, sys
import pcbnew
import pcbkit
import design as D
from route_main import Router

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'endcap', 'solace_endcap.kicad_pcb')
S, PW = 0.2, 0.3
OUTLINE = [(-9.75, -7.75), (9.75, -7.75), (9.75, 7.75), (-9.75, 7.75)]
PL = {'SW4': (0.0, 0.0, 90, 'F'), 'J7': (0.0, -1.9, 180, 'B')}


def route(r):
    w = r.w
    w('ENC_A_X', 'B', S, 'SW4.A', (3.81, -2.5), 'J7.1')
    w('ENC_B_X', 'B', S, 'SW4.B', (1.27, 2.5), 'J7.2')
    w('ENC_SW_X', 'B', S, 'SW4.1', (-7.25, -3.9), (-1.27, -3.9), 'J7.3')


def build():
    k = pcbkit.Kit(x0=-10, x1=10, y0=-8, y1=8, ytop=8)
    k.b.SetCopperLayerCount(2)
    k.load_netlist(os.path.join(HERE, '..', 'endcap', 'solace_endcap.net'))
    k.rules()
    k.rounded_outline(r=1.0)
    for ref, p in D.PARTS.items():
        if p.board == 'endcap':
            x, y, rot, s = PL[ref]
            k.place(p, x, y, rot, s)
    r = Router(k)
    route(r)
    for lay in ('F', 'B'):
        k.zone('GND', lay, OUTLINE, priority=0, clearance=0.25, minw=0.25, thermal=True, name='GND ' + lay)
    return k


if __name__ == '__main__':
    k = build()
    k.save(OUT)
    for f in k.b.GetFootprints():
        for p in f.Pads():
            print(f.GetReference(), p.GetNumber(), p.GetNetname(), k.C(p.GetPosition()))
