"""3-up assembly panel of the main board for JLC standard (double-sided) PCBA, which needs at least 70 x 70 mm,
edge rails and fiducials.
usage: "C:/Program Files/KiCad/10.0/bin/python.exe" panel.py      (writes hardware/panel/, then run fab.py)

Layout (case coordinates of copy 1, x across, y along from the jack end; copies 2 and 3 sit 25 mm further in +x):
  three boards side by side with 3 mm milled gaps, inside a 5 mm frame on all four sides -> 88 x 106.3 mm.
  The frame keeps every overhanging part (jack 2.2 mm off the end, microSD 1.1 mm, USB-C and buttons 0.5 mm off
  the sides) inside the panel.
Tabs: mouse bites, 0.5 mm NPTH at <= 0.8 mm pitch, centred 0.15 mm OUTSIDE the board edge. Copper runs within
  0.35 mm of most of the outline, so holes that bite into the board don't fit; this way a snapped board keeps
  nubs of at most 0.15 mm, inside the case's 0.30 mm side / 0.20 mm end clearance (sand them flush anyway).
  Positions are where no copper comes within 0.25 mm of a hole and no courtyard within 0.3 mm of the edge
  (found by scanning the board), away from the jack, buttons, USB-C, microSD and crystals.
Copies 2 and 3 get net names 'Board_2-<net>' and designators '<ref>_2' (JLC wants unique designators across the
  panel); their silkscreen still shows the plain designator.
"""
import os, sys, shutil, subprocess, json, collections
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
HW = os.path.abspath(os.path.join(HERE, '..'))
SRC = os.path.join(HW, 'main', 'solace_main.kicad_pcb')
OUTDIR = os.path.join(HW, 'panel')
OUT = os.path.join(OUTDIR, 'solace_main_panel.kicad_pcb')
KI = r'C:/Program Files/KiCad/10.0/share/kicad/footprints'
CLI = r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
mm = pcbnew.FromMM

N, PITCH = 3, 25.0                       # copies, board-to-board step in x (22 mm board + 3 mm gap)
BX0, BX1, BY0, BY1 = -11.0, 11.0, 1.7, 92.0
GAP, RAIL = 3.0, 5.0
FX0, FX1 = BX0 - GAP - RAIL, BX1 + (N - 1) * PITCH + GAP + RAIL      # panel outline
FY0, FY1 = BY0 - GAP - RAIL, BY1 + GAP + RAIL
MB_D, MB_PITCH, MB_OFF = 0.5, 0.8, 0.15  # mouse-bite hole, max pitch, centre distance outside the board edge
# tabs: (centre along the edge, width). Side tabs join neighbouring boards (and the outer boards to the side rails)
SIDE_TABS = [(19.3, 2.4), (88.65, 2.4)]
END_TABS = {'J': [(2.6, 3.0), (7.7, 3.0)],      # jack end (y = 1.7): clear of the jack, its overhang and USB-C
            'T': [(-7.75, 3.0), (7.7, 3.0)]}     # top end (y = 92): either side of the end-cap connector J5
FID = [(-9.0, FY0 + RAIL / 2), (59.0, FY0 + RAIL / 2), (-9.0, FY1 - RAIL / 2)]   # asymmetric, same spots both sides
TOOL_D = 1.152                                    # JLC SMT tooling hole
TOOL = [(FX0 + RAIL / 2, FY0 + RAIL / 2), (FX1 - RAIL / 2, FY0 + RAIL / 2),
        (FX0 + RAIL / 2, FY1 - RAIL / 2), (FX1 - RAIL / 2, FY1 - RAIL / 2)]


def K(x, y):
    return pcbnew.VECTOR2I(mm(111.0 + x), mm(192.0 - y))


def rect(x0, y0, x1, y1):
    p = pcbnew.SHAPE_POLY_SET(); p.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        v = K(x, y); p.Append(v.x, v.y)
    return p


def dup(item):
    try:
        d = item.Duplicate(False)               # (addToParentGroup) on most item types in KiCad 10
    except TypeError:
        d = item.Duplicate()
    return d.Cast() if hasattr(d, 'Cast') else d


def hole_fp(b, ref, d, pts):
    """board-only footprint of unplated holes (mouse bites, tooling holes): not in the BOM or CPL."""
    f = pcbnew.FOOTPRINT(b)
    f.SetReference(ref); f.Reference().SetVisible(False); f.Value().SetVisible(False)
    f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
    f.SetPosition(K(*pts[0]))
    b.Add(f)
    for x, y in pts:
        p = pcbnew.PAD(f)
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        p.SetShape(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.PADSTACK.ALL_LAYERS, pcbnew.VECTOR2I(mm(d), mm(d)))
        p.SetDrillSize(pcbnew.VECTOR2I(mm(d), mm(d)))
        p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        p.SetNumber('')
        f.Add(p)
        p.SetPosition(K(x, y))
    return f


def keepout(b, x0, y0, x1, y1):
    """no copper pour where a tab joins the board: the board edge isn't there any more, so without this the
    planes would fill out to the break line."""
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]
    z.SetLayerSet(ls)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(K(x, y))
    b.Add(z)


def holes_along(c, w):
    n = int(w / MB_PITCH + 0.999) + 1           # holes from one tab side to the other, pitch <= MB_PITCH
    return [c - w / 2 + w * i / (n - 1) for i in range(n)]


def build():
    # load every copy first, and remove nothing until the end: after BOARD.Remove(), KiCad 10's Python binding
    # hands back boards and net lists as bare SwigPyObjects
    pan = pcbnew.LoadBoard(SRC)                 # copy 1 stays where it is, with the source's rules and stack-up
    keep = [pcbnew.PCB_IO_MGR.Load(pcbnew.PCB_IO_MGR.KICAD_SEXP, SRC) for _ in range(2, N + 1)]
    outline = pcbnew.SHAPE_POLY_SET()
    assert pan.GetBoardPolygonOutlines(outline, False)
    old_edges = [d for d in pan.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    for i, s in zip(range(2, N + 1), keep):
        off = pcbnew.VECTOR2I(mm((i - 1) * PITCH), 0)
        nets = {}
        for code, net in s.GetNetInfo().NetsByNetcode().items():
            if code == 0:
                nets[0] = pan.FindNet(0)
            else:
                n = pcbnew.NETINFO_ITEM(pan, f'Board_{i}-{net.GetNetname()}'); pan.Add(n); nets[code] = n
        for t in s.GetTracks():
            d = dup(t); d.SetNet(nets[t.GetNetCode()]); d.Move(off); pan.Add(d)
        for z in s.Zones():
            d = dup(z)
            if not z.GetIsRuleArea():
                d.SetNet(nets[z.GetNetCode()])
            d.Move(off); pan.Add(d)
        for g in s.GetDrawings():
            if g.GetLayer() != pcbnew.Edge_Cuts:
                d = dup(g); d.Move(off); pan.Add(d)
        for f in s.GetFootprints():
            d = dup(f)
            for p in d.Pads():
                p.SetNet(nets[p.GetNetCode()])
            d.Move(off)
            ref = f.GetReference()
            d.SetReference(f'{ref}_{i}')
            r = d.Reference()
            if r.IsVisible():                   # keep the plain designator on the silkscreen
                t = pcbnew.PCB_TEXT(pan)
                t.SetAttributes(r)
                t.SetText(ref); t.SetLayer(r.GetLayer())
                t.SetTextAngle(r.GetDrawRotation()); t.SetKeepUpright(False)
                t.SetPosition(r.GetPosition())
                pan.Add(t)
                r.SetVisible(False)
            pan.Add(d)
    # ---- board outlines + frame + tabs -> one substrate; its outline is the Edge.Cuts
    sub = rect(FX0, FY0, FX1, FY1)
    sub.BooleanSubtract(rect(FX0 + RAIL, FY0 + RAIL, FX1 - RAIL, FY1 - RAIL))
    nb = 0
    for i in range(N):
        o = pcbnew.SHAPE_POLY_SET(outline); o.Move(pcbnew.VECTOR2I(mm(i * PITCH), 0)); sub.BooleanAdd(o)
        dx = i * PITCH
        for yc, w in SIDE_TABS:                 # both long edges: to the neighbour or to the side rail
            for edge, sgn in ((BX0, -1), (BX1, 1)):
                x = dx + edge
                sub.BooleanAdd(rect(min(x, x + sgn * GAP) - 0.3, yc - w / 2, max(x, x + sgn * GAP) + 0.3, yc + w / 2))
                hx = x + sgn * MB_OFF
                hole_fp(pan, f'MB{(nb := nb + 1)}', MB_D, [(hx, y) for y in holes_along(yc, w)])
                keepout(pan, min(x, x - sgn * 0.35), yc - w / 2 - 0.4, max(x, x - sgn * 0.35), yc + w / 2 + 0.4)
        for name, tabs in END_TABS.items():
            y, sgn = (BY0, -1) if name == 'J' else (BY1, 1)
            for xc, w in tabs:
                x = dx + xc
                sub.BooleanAdd(rect(x - w / 2, min(y, y + sgn * GAP) - 0.3, x + w / 2, max(y, y + sgn * GAP) + 0.3))
                hole_fp(pan, f'MB{(nb := nb + 1)}', MB_D, [(xx, y + sgn * MB_OFF) for xx in holes_along(x, w)])
                keepout(pan, x - w / 2 - 0.4, min(y, y - sgn * 0.35), x + w / 2 + 0.4, max(y, y - sgn * 0.35))
    sub.Simplify()
    assert sub.OutlineCount() == 1, sub.OutlineCount()
    chains = [sub.Outline(0)] + [sub.Hole(0, h) for h in range(sub.HoleCount(0))]
    for ch in chains:
        ps = pcbnew.SHAPE_POLY_SET(); ps.AddOutline(ch)
        e = pcbnew.PCB_SHAPE(pan, pcbnew.SHAPE_T_POLY)
        e.SetPolyShape(ps); e.SetFilled(False); e.SetLayer(pcbnew.Edge_Cuts); e.SetWidth(mm(0.05))
        pan.Add(e)
    # ---- fiducials (both sides, for double-sided placement) and tooling holes on the rails
    for side in ('F', 'B'):
        for j, (x, y) in enumerate(FID):
            f = pcbnew.FootprintLoad(os.path.join(KI, 'Fiducial.pretty'), 'Fiducial_1mm_Mask2mm')
            f.SetFPID(pcbnew.LIB_ID('Fiducial', 'Fiducial_1mm_Mask2mm'))
            pan.Add(f)
            f.SetReference(f'FID{j + 1}' + ('' if side == 'F' else 'B')); f.Reference().SetVisible(False); f.Value().SetVisible(False)
            f.SetPosition(K(x, y))
            if side == 'B':
                f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetAttributes(pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY)
    for j, (x, y) in enumerate(TOOL):
        hole_fp(pan, f'TH{j + 1}', TOOL_D, [(x, y)])
    # ---- rail text: JLC's order number goes here ("Specify a location" on the order), and a panel label
    for txt, (x, y), h in (('JLCJLCJLCJLC', ((FX0 + FX1) / 2, FY1 - RAIL / 2), 1.0),
                           ('Solace Mini main board - 3-up panel', ((FX0 + FX1) / 2, FY0 + RAIL / 2), 1.2)):
        t = pcbnew.PCB_TEXT(pan); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(0.16)); t.SetPosition(K(x, y))
        pan.Add(t)
    for d in old_edges:                         # copy 1's own outline: the panel outline replaces it
        pan.Remove(d)
    os.makedirs(OUTDIR, exist_ok=True)
    pcbnew.SaveBoard(OUT, pan)
    shutil.copy(os.path.join(HW, 'main', 'solace_main.kicad_pro'), OUT[:-10] + '.kicad_pro')
    print(f'panel {FX1 - FX0:.1f} x {FY1 - FY0:.1f} mm, {N} boards, {nb} mouse-bite rows,',
          f'{len(pan.GetFootprints())} footprints, slots {len(chains) - 1}')


SKIP = {'silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'nonmirrored_text_on_back_layer', 'text_height',
        'text_thickness', 'lib_footprint_mismatch', 'lib_footprint_issues'}


def drc():
    """refill the planes (with the tab keep-outs) and summarise DRC; expected: the source board's counts x 3."""
    rep = os.path.join(OUTDIR, 'drc.json')
    subprocess.run([CLI, 'pcb', 'drc', '--severity-all', '--refill-zones', '--save-board', '--format', 'json',
                    '--units', 'mm', '--output', rep, OUT], capture_output=True)
    d = json.load(open(rep))
    cnt = collections.Counter(v['type'] for v in d['violations'] if v['type'] not in SKIP)
    print('panel DRC', dict(cnt), 'unconnected', len(d.get('unconnected_items', [])))
    for v in d['violations']:
        if v['type'] not in SKIP | {'courtyards_overlap', 'npth_inside_courtyard'}:
            print('  ', v['type'], ' | '.join(f"{i['description'][:60]} @({i['pos']['x'] - 111:.2f},{192 - i['pos']['y']:.2f})" for i in v['items']))


if __name__ == '__main__':
    build()
    drc()
