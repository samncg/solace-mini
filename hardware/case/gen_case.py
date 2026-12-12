"""Solace Mini 3D-printed case: front shell, back lid, knob, accent collar, three button caps.

Coordinates are the board's case frame (mm):
  x  across the stick, + = right wall (USB-C, microSD), - = left wall (buttons)
  y  along the stick from the bottom outer face (jack end, y 0) to the top outer face (y 102.2)
  z  through the stick, + = display side.  Main board B.Cu at z 0.25, F.Cu at z 1.85.
Board part positions come from ../gen/geometry.json (written by gen_pcb.py), so a board change is
picked up on the next run.

Run with the system Python that has CadQuery 2.x:   python gen_case.py
Writes out/<part>.step and out/<part>.stl, prints the interference report and exits 1 if any
part collides with the board, its parts, the display module, the battery or the encoder.
"""
import json, os, sys, math
import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
GEO = json.load(open(os.path.join(HERE, '..', 'gen', 'geometry.json')))
V = cq.Vector

# ---------------------------------------------------------------- envelope
W, D, T, C = 25.0, 20.5, 1.2, 2.0          # width, depth, wall, outer chamfer on the long edges
CI = 1.3                                    # inner chamfer that keeps the wall 1.2 mm across the chamfer
E, L = 1.5, 102.2                           # end-wall thickness, body length
XO, ZO = W / 2, D / 2                       # 12.5, 10.25 outer
XI, ZI = XO - T, ZO - T                     # 11.3, 9.05 inner
ZS = 0.25                                   # split plane = board back face
ZB1 = 1.85                                  # board front face
LID_Y0, LID_Y1 = E + 0.15, L - E - 0.15     # lid ends, 0.15 mm from the end walls


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, axis, c, a0, a1):
    """cylinder of radius r along axis 'x' | 'y' | 'z' from a0 to a1; c = the other two coordinates in xyz order"""
    if axis == 'x':
        return cq.Solid.makeCylinder(r, a1 - a0, V(a0, c[0], c[1]), V(1, 0, 0))
    if axis == 'y':
        return cq.Solid.makeCylinder(r, a1 - a0, V(c[0], a0, c[1]), V(0, 1, 0))
    return cq.Solid.makeCylinder(r, a1 - a0, V(c[0], c[1], a0), V(0, 0, 1))


def stadium_x(x0, x1, yc, zc, ly, hz):
    """stadium hole through a side wall (axis x): ly long along y, hz tall along z, round ends"""
    r = hz / 2
    s = box(x0, x1, yc - ly / 2 + r, yc + ly / 2 - r, zc - r, zc + r)
    s = s.fuse(cyl(r, 'x', (yc - ly / 2 + r, zc), x0, x1)).fuse(cyl(r, 'x', (yc + ly / 2 - r, zc), x0, x1))
    return s


def octa(x, z, y0, y1, ch):
    return cq.Workplane().add(box(-x, x, y0, y1, -z, z)).edges('|Y').chamfer(ch).val()


def U(*solids):
    s = solids[0]
    for o in solids[1:]:
        s = s.fuse(o)
    return s.clean()


# ---------------------------------------------------------------- board-derived positions
def fp(ref):
    return next(f for f in GEO['fps'] if f['ref'] == ref)


J1 = fp('J1')['pos']                         # jack: axis along y at x = J1[0]
JACK_Z = ZB1 + 2.6                           # nose centre (PJ-342: 5 mm nose, ~5.1 mm tall)
JACK_TIP = J1[1] - 8.85                      # nose tip y (body face is 2.4 mm in front of the first peg)
J2 = fp('J2')['pos']                         # USB-C: mating face at x = 10.95, shell 8.94 x 3.26
USB_Y, USB_Z = J2[1], ZB1 + 3.26 / 2
J3 = fp('J3')['pos']                         # microSD (B side, rot 270): shell front at x = J3.x + 9.57
SD_FRONT = J3[0] + 9.57
SD_Y0, SD_Y1 = J3[1] - 7.4, J3[1] + 7.4      # shell 14.8 wide
CARD_Y0, CARD_Y1 = J3[1] - 3.9, J3[1] + 7.1  # card (11 wide) centred on the contact row
BTN_Y = [fp(r)['pos'][1] for r in ('SW3', 'SW2', 'SW1')]
BTN_TIP = fp('SW1')['pos'][0] - 1.5 - 0.84   # plunger tip: front legs 1.5 ahead of the guide pegs, plunger 0.84
BTN_Z = ZS - 1.7                             # plunger axis 1.7 mm off the mounting face

# end cap and encoder (PEC12R-4220F on the end-cap board, rows of pins along x)
CAP_Y0, CAP_Y1 = 92.6, 94.2                  # end-cap board, its front face carries the encoder
ENC_HX, ENC_HZ = 6.7, 6.2                    # housing half sizes (13.4 along the pin rows, 12.4 across)
ENC_TOP = CAP_Y1 + 6.1                       # 100.3
BOSS_TOP = CAP_Y1 + 11.1                     # 105.3, 7 mm boss
SHAFT_TOP = CAP_Y1 + 20.0                    # 114.2
FLAT_FROM = SHAFT_TOP - 7.0                  # D-flat over the top 7 mm


def free_runs(side, layer, lo, hi, reach=10.3, pad=0.3, minlen=3.0, extra=()):
    """y-intervals along one long edge where no part on that board side reaches past |x| = reach"""
    blocked = list(extra)
    for f in GEO['fps']:
        if f['side'] != layer or not f['cy']:
            continue
        (x0, y0), (x1, y1) = f['cy']
        if (side > 0 and x1 > reach) or (side < 0 and x0 < -reach):
            blocked.append((y0 - pad, y1 + pad))
    blocked.sort()
    runs, y = [], lo
    for a, b in blocked:
        if b <= y:
            continue
        if a > y and a - y >= minlen:
            runs.append((y, min(a, hi)))
        y = max(y, b)
        if y >= hi:
            break
    if hi - y >= minlen:
        runs.append((y, hi))
    return [(round(a, 2), round(b, 2)) for a, b in runs if b - a >= minlen]


# ---------------------------------------------------------------- shells
outer = octa(XO, ZO, 0, L, C)
inner = octa(XI, ZI, E, L - E, CI)
shell = outer.cut(inner)

# plain butt joint at the split plane (a lap joint in a 1.2 mm wall would leave 0.6 mm strips, too thin
# for MJF); the lid is located by its bottom tongue and by its end-cap blocks, which rise past the split
front = shell.cut(box(-13, 13, E, L - E, -11, ZS))
lid = shell.intersect(box(-13, 13, LID_Y0, LID_Y1, -11, ZS))

# ---- front shell features
add, cut = [], []
# display window with a 0.6 mm outside chamfer
cut.append(box(-7.8, 7.8, 21.4, 75.1, ZI - 0.5, ZO + 0.5))
w0 = cq.Wire.makePolygon([V(-7.8, 21.4, ZO - 0.6), V(7.8, 21.4, ZO - 0.6), V(7.8, 75.1, ZO - 0.6), V(-7.8, 75.1, ZO - 0.6)], close=True)
w1 = cq.Wire.makePolygon([V(-8.5, 20.7, ZO + 0.1), V(8.5, 20.7, ZO + 0.1), V(8.5, 75.8, ZO + 0.1), V(-8.5, 75.8, ZO + 0.1)], close=True)
cut.append(cq.Solid.makeLoft([w0, w1]))
# jack: 5.5 mm hole for the 5 mm nose, 8.5 mm x 0.35 mm counterbore so the nose (tip 0.2 mm proud of the
# wall) ends up 0.15 mm under the face and big plug bodies still seat on it
cut.append(cyl(2.75, 'y', (J1[0], JACK_Z), -1, E + 0.5))
cut.append(cyl(4.25, 'y', (J1[0], JACK_Z), -1, 0.35))
# USB-C: 9.0 x 3.3 stadium for the plug shell, 12.4 x 6.2 x 0.5 mm counterbore for the overmould (0.7 mm wall left)
cut.append(stadium_x(XI - 0.3, XO + 1, USB_Y, USB_Z, 9.0, 3.3))
usb_cb = stadium_x(XO - 0.5, XO + 1, USB_Y, USB_Z, 12.4, 6.2)
cut.append(usb_cb)
# encoder boss: U-slot open toward the lid so the end-cap board drops in like everything else;
# the lid's filler post closes it under the boss.  Plus the recess that seats the accent collar.
cut.append(cyl(3.8, 'y', (0, 0), L - E - 1, L + 1))
cut.append(box(-3.8, 3.8, L - E - 1, L + 1, -ZO - 1, 0))
cut.append(cyl(8.65, 'y', (0, 0), L - 0.4, L + 1))
# two M2 countersunk screws through the top wall into the lid's insert blocks
SCREWS = [(-9.15, -6.75), (9.15, -6.75)]
for sx, sz in SCREWS:
    cut.append(cyl(1.2, 'y', (sx, sz), L - E - 1, L + 1))
    cut.append(cq.Solid.makeCone(1.2, 2.05, 0.85, V(sx, L - 0.85, sz), V(0, 1, 0)))
    cut.append(cyl(2.05, 'y', (sx, sz), L - 0.001, L + 1))
# slot in the bottom wall for the lid's tongue
cut.append(box(-7.15, 7.15, 0.85, E + 0.1, -9.75, -7.65))     # 0.85 mm of wall left behind it
# board rails under the board's front face, where no front-side part comes within 0.7 mm of the edge
RAILS_F = {s: free_runs(s, 'F', 3.0, 91.5) for s in (1, -1)}
for s, runs in RAILS_F.items():
    for a, b in runs:
        x0, x1 = (10.45, XI + 0.01) if s > 0 else (-XI - 0.01, -10.45)
        add.append(box(x0, x1, a, b, ZB1 + 0.05, ZB1 + 1.05))
# display-module side guides (module 19.35 wide)
for s in (1, -1):
    for a, b in ((22, 32), (44, 54), (66, 76)):
        x0, x1 = (9.85, XI + 0.01) if s > 0 else (-XI - 0.01, -9.85)
        add.append(box(x0, x1, a, b, 6.0, ZI + 0.01))
# end-cap cradle, front half: side ribs behind / in front of the end-cap board, edge stops
for s in (1, -1):
    sx = lambda a, b: (a, b) if s > 0 else (-b, -a)
    add.append(box(*sx(8.3, XI + 0.01), 92.05, CAP_Y0 - 0.05, 2.2, ZI + 0.01))        # behind
    add.append(box(*sx(7.0, XI + 0.01), CAP_Y1 + 0.05, CAP_Y1 + 0.55, 2.2, ZI + 0.01))  # in front
    add.append(box(*sx(10.15, XI + 0.01), 92.05, CAP_Y1 + 0.55, 2.2, ZI + 0.01))      # x stop
add.append(box(-10.3, 10.3, 92.05, CAP_Y1 + 0.55, 8.15, ZI + 0.01))                    # z stop
front = U(front, *add).cut(U(*cut))

# ---- lid features
add, cut = [], []
# tongue that hooks into the bottom wall
add.append(box(-7.0, 7.0, 0.95, LID_Y0 + 0.15, -9.6, -7.8))
# ribs that hold the board's back face, where no back-side part comes within 0.7 mm of the edge
RAILS_B = {s: free_runs(s, 'B', 3.0, 91.5, extra=[(y - 3.8, y + 3.8) for y in BTN_Y] if s < 0 else ()) for s in (1, -1)}   # clear of the cap flanges
for s, runs in RAILS_B.items():
    for a, b in runs:
        x0, x1 = (10.45, XI + 0.01) if s > 0 else (-XI - 0.01, -10.45)
        add.append(box(x0, x1, a, b, ZS - 1.0, ZS - 0.05))
# end-cap cradle, back half
for s in (1, -1):
    sx = lambda a, b: (a, b) if s > 0 else (-b, -a)
    add.append(box(*sx(8.3, XI + 0.01), 92.05, CAP_Y0 - 0.05, -ZI - 0.01, ZS - 0.55))
    add.append(box(*sx(10.15, XI + 0.01), 92.05, CAP_Y1 + 0.55, -ZI - 0.01, ZS))
    add.append(box(*sx(10.15, XI - 0.02), 92.05, CAP_Y1 + 0.55, ZS - 0.01, 2.1))     # rises past the split: locates the lid
    # insert block: also the front stop for the end-cap board on this side
    add.append(box(*sx(7.0, XI + 0.01), CAP_Y1 + 0.05, L - E - 0.05, -ZI - 0.01, -4.4))
add.append(box(-10.3, 10.3, 92.05, CAP_Y1 + 0.55, -ZI - 0.01, -8.15))
# battery: side guides and an end stop past the protection board
for s in (1, -1):
    for a, b in ((8, 12), (30, 34), (52, 56)):
        x0, x1 = (10.2, XI + 0.01) if s > 0 else (-XI - 0.01, -10.2)
        add.append(box(x0, x1, a, b, -ZI - 0.01, -5.5))
add.append(box(-8, 8, 65.0, 66.0, -ZI - 0.01, -6.6))
# filler post for the top wall's U-slot (0.05 mm clear each side), concave round the boss
filler = box(-3.75, 3.75, LID_Y1 - 0.05, L, -ZO, 0).cut(cyl(3.8, 'y', (0, 0), L - E - 2, L + 1)).intersect(outer)
filler = filler.cut(cyl(8.65, 'y', (0, 0), L - 0.4, L + 1))
add.append(filler)
lid = U(lid, *add)
# M2 heat-set inserts (3.2 mm hole, 4 mm deep) for the top screws
for sx, sz in SCREWS:
    cut.append(cyl(1.6, 'y', (sx, sz), L - E - 4.05, L))
# button openings in the left wall (caps 5.0 x 2.4)
for y in BTN_Y:
    cut.append(box(-XO - 1, -XI + 0.3, y - 2.85, y + 2.85, BTN_Z - 1.3, BTN_Z + 1.3))
# microSD: one opening the width of the socket shell (its front sits 0.73 mm inside the outer face),
# open to the split plane; the card comes out through it
cut.append(box(XI - 0.1, XO + 1, SD_Y0 - 0.2, SD_Y1 + 0.2, ZS - 2.1, ZS + 0.06))
# name on the back, 0.3 mm deep
txt = (cq.Workplane(cq.Plane(origin=(0, 47, -ZO), xDir=(0, -1, 0), normal=(0, 0, -1)))
       .text('SOLACE MINI', 3.0, -0.3, font='Arial', kind='bold', halign='center', valign='center'))
cut.append(txt.val())
lid = lid.cut(U(*cut))

# ---------------------------------------------------------------- small parts
COLLAR_Y0 = L - 0.4
collar = cyl(8.5, 'y', (0, 0), COLLAR_Y0, COLLAR_Y0 + 1.2).cut(cyl(3.8, 'y', (0, 0), COLLAR_Y0 - 1, COLLAR_Y0 + 2))

KNOB_Y0, KNOB_Y1 = COLLAR_Y0 + 1.2 + 1.0, SHAFT_TOP + 1.0     # 1.0 mm over the collar (switch travel 0.5 +/- 0.3)
knob = cyl(8.0, 'y', (0, 0), KNOB_Y0, KNOB_Y1)
knob = cq.Workplane().add(knob).faces('>Y').edges().fillet(0.8).faces('<Y').edges().chamfer(0.3).val()
grip = []
for i in range(36):
    a = 2 * math.pi * i / 36
    g = cyl(0.45, 'y', (8.15 * math.cos(a), 8.15 * math.sin(a)), KNOB_Y0 + 1.0, KNOB_Y1 - 1.6)
    grip.append(g)
knob = knob.cut(U(*grip))
knob = knob.cut(cyl(3.8, 'y', (0, 0), KNOB_Y0 - 1, BOSS_TOP + 0.3))           # over the 7 mm boss
knob = knob.cut(cyl(3.025, 'y', (0, 0), BOSS_TOP, FLAT_FROM + 0.2))           # round part of the shaft
dbore = cyl(3.025, 'y', (0, 0), FLAT_FROM + 0.2, SHAFT_TOP + 0.2).cut(box(-4, 4, FLAT_FROM, SHAFT_TOP + 1, -4, -3.025 + 1.5 + 0.025))
knob = knob.cut(dbore)                                                        # D: 6.05 / 4.55 mm
knob = knob.cut(box(-0.4, 0.4, KNOB_Y1 - 0.5, KNOB_Y1 + 1, 1.8, 7.3))         # index groove, fill orange

caps = []
for y in BTN_Y:
    cx1 = BTN_TIP - 0.15                    # inner face 0.15 mm off the plunger tip
    zc = (BTN_Z - 1.15, BTN_Z + 1.05)      # top 0.65 mm under the board: clears the 0402s beside the switches
    body = box(-XO - 0.5, cx1, y - 2.65, y + 2.65, *zc)                     # 5.3 x 2.2, 0.5 mm proud
    body = cq.Workplane().add(body).edges('|X').fillet(0.6).faces('<X').edges().fillet(0.3).val()
    parts = [body]
    for sgn in (1, -1):
        yy = lambda a, b: (y + a, y + b) if sgn > 0 else (y - b, y - a)
        parts.append(box(cx1 - 0.01, -10.85, *yy(1.3, 2.65), *zc))          # side bars either side of the plunger
        parts.append(box(-XI + 0.02, -10.75, *yy(2.0, 3.6), *zc))          # flange on the wall's inner face
        parts.append(box(-10.76, -10.2, *yy(2.65, 3.6), *zc))              # flange, past the switch legs
    caps.append(U(*parts))

PARTS = {'front_shell': front, 'back_lid': lid, 'knob': knob, 'collar': collar,
         'button_cap_1': caps[0], 'button_cap_2': caps[1], 'button_cap_3': caps[2]}

# ---------------------------------------------------------------- what goes inside (for the fit check)
ins = {}
ins['board'] = box(-11, 11, 1.7, 92.0, ZS, ZB1)
for f in GEO['fps']:
    if not f['cy'] or f['ref'] in ('J1', 'J2', 'J3', 'J4', 'SW1', 'SW2', 'SW3'):
        continue
    (x0, y0), (x1, y1) = f['cy']
    x0, x1 = max(x0, -11), min(x1, 11)
    area = (x1 - x0) * (f['cy'][1][1] - y0)
    h = 0.15 if f['ref'].startswith(('TP', 'J6', 'J5', 'BT')) else (1.0 if f['side'] == 'F' else (0.6 if area < 2.5 else 2.0))
    ins['part ' + f['ref']] = box(x0, x1, y0, y1, ZB1, ZB1 + h) if f['side'] == 'F' else box(x0, x1, y0, y1, ZS - h, ZS)
ins['jack body'] = box(J1[0] - 3.2, J1[0] + 3.2, J1[1] - 6.85, J1[1] + 5.15, ZB1, ZB1 + 5.1)
ins['jack nose'] = cyl(2.5, 'y', (J1[0], JACK_Z), JACK_TIP, J1[1] - 6.85)
ins['usb-c'] = box(3.65, 10.95, 3.0, 11.94, ZB1, ZB1 + 3.26)
ins['usb plug'] = U(stadium_x(10.95, 12.5, USB_Y, USB_Z, 8.25, 2.4), stadium_x(12.5, 20, USB_Y, USB_Z, 12.0, 6.0))
ins['microSD shell'] = box(J3[0] - 4.92, SD_FRONT, SD_Y0, SD_Y1, ZS - 1.85, ZS)
ins['microSD card'] = box(SD_FRONT + 2.65 - 15, SD_FRONT + 2.65, CARD_Y0, CARD_Y1, ZS - 1.45, ZS - 0.45)
ins['header J4 + spacer'] = box(-8.9, 8.9, 86.2, 88.8, ZB1, 6.05)
for i, y in enumerate(BTN_Y):
    ins[f'switch {i+1}'] = U(box(BTN_TIP + 0.84, BTN_TIP + 0.84 + 2.56, y - 2.25, y + 2.25, ZS - 3.3, ZS),
                             cyl(1.0, 'x', (y, BTN_Z), BTN_TIP, BTN_TIP + 0.84))
ins['module pcb'] = box(-9.675, 9.675, 14, 89.5, 6.05, 7.05)
ins['module frame'] = box(-9.6, 9.6, 16, 80.5, 7.05, 7.45)
ins['module glass'] = box(-9.5, 9.5, 18, 78.5, 7.45, ZI - 0.05)
ins['battery'] = box(-10, 10, 2, 62, -8.85, -2.85)
ins['battery pcm'] = box(-9, 9, 62, 64.8, -7.85, -3.85)
ins['end-cap board'] = box(-10, 10, CAP_Y0, CAP_Y1, -8, 8)
ins['end-cap wires'] = box(-4.6, 4.6, 90.0, CAP_Y0, -3.5, ZS)
ins['encoder leads (trimmed to 1 mm)'] = U(box(-7.6, -6.9, CAP_Y0 - 1.0, CAP_Y0, -2.9, 2.9), box(6.9, 7.6, CAP_Y0 - 1.0, CAP_Y0, -2.9, 2.9),
                                         box(-1.4, 1.0, CAP_Y0 - 1.0, CAP_Y0, -6.8, -4.5), box(-1.4, 1.0, CAP_Y0 - 1.0, CAP_Y0, 4.5, 6.8))
ins['encoder housing'] = box(-ENC_HX, ENC_HX, CAP_Y1, ENC_TOP, -ENC_HZ, ENC_HZ)
ins['encoder boss'] = cyl(3.5, 'y', (0, 0), ENC_TOP, BOSS_TOP)
ins['encoder shaft'] = cyl(3.0, 'y', (0, 0), BOSS_TOP, SHAFT_TOP).cut(box(-4, 4, FLAT_FROM, SHAFT_TOP + 1, -4, -1.5))
for sx, sz in SCREWS:
    ins[f'M2x5 screw {sx:+.0f}'] = U(cyl(0.95, 'y', (sx, sz), L - 5, L - 0.85), cq.Solid.makeCone(0.95, 1.9, 0.85, V(sx, L - 0.85, sz), V(0, 1, 0)))


def vol(a, b):
    try:
        i = a.intersect(b)
        return i.Volume() if i.isValid() else 0.0
    except Exception:
        return -1.0


def check():
    bad = 0
    assert vol(PARTS['front_shell'], box(-12.5, -11, 40, 41, 0, 5)) > 1, 'checker broken'
    print('fit check (overlap volume, mm^3; should be 0):')
    for pn, ps in PARTS.items():
        bb = ps.BoundingBox()
        for n, s in ins.items():
            sb = s.BoundingBox()
            if sb.xmin > bb.xmax or sb.xmax < bb.xmin or sb.ymin > bb.ymax or sb.ymax < bb.ymin or sb.zmin > bb.zmax or sb.zmax < bb.zmin:
                continue
            v = vol(ps, s)
            if abs(v) > 1e-4:
                bad += 1
                print(f'  !! {pn:13s} x {n:32s} {v:9.4f}')
    # case parts against each other
    names = list(PARTS)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = vol(PARTS[names[i]], PARTS[names[j]])
            if abs(v) > 1e-4:
                bad += 1
                print(f'  !! {names[i]:13s} x {names[j]:32s} {v:9.4f}')
    print('  collisions:', bad)
    return bad


def gap_report():
    """smallest distances that set the fit, for the README"""
    rows = [('board edge to wall', XI - 11), ('board bottom end to end wall', 1.7 - E),
            ('USB-C face to outer wall', XO - 10.95), ('USB-C face to counterbore floor', XO - 0.5 - 10.95),
            ('jack nose tip to outer face', JACK_TIP), ('microSD shell front to outer wall', XO - SD_FRONT),
            ('card edge out of the case (locked)', SD_FRONT + 2.65 - XO), ('plunger tip to button cap', 0.15),
            ('knob to collar (switch travel 0.5 +/- 0.3)', KNOB_Y0 - COLLAR_Y0 - 1.2),
            ('jack body to display module pcb (y)', 14.0 - (J1[1] + 5.15)),
            ('encoder housing to top wall', L - E - ENC_TOP)]
    for n, v in rows:
        print(f'  {n:44s} {v}')


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for n, s in PARTS.items():
        assert s.isValid(), n
        cq.exporters.export(cq.Workplane().add(s), os.path.join(OUT, n + '.step'))
        cq.exporters.export(cq.Workplane().add(s), os.path.join(OUT, n + '.stl'), tolerance=0.02, angularTolerance=0.15)
        bb = s.BoundingBox()
        print(f'{n:13s} {bb.xlen:6.2f} x {bb.ylen:6.2f} x {bb.zlen:6.2f} mm  {s.Volume() / 1000:6.2f} cm3')
    ref = [s for n, s in ins.items() if not n.startswith(('part ', 'usb plug', 'M2x5'))]
    cq.exporters.export(cq.Workplane().add(cq.Compound.makeCompound(ref)), os.path.join(OUT, 'ref_internals.stl'),
                        tolerance=0.05, angularTolerance=0.3)     # board, module, battery, encoder... for renders only
    print('front rails', RAILS_F)
    print('lid ribs   ', RAILS_B)
    gap_report()
    sys.exit(1 if check() else 0)
