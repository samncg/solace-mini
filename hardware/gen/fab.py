"""Production outputs for JLCPCB: refilled zones, Gerbers + drill (zipped), BOM and CPL csv per board.
usage: python -I fab.py        (writes hardware/fab/<board>/)
'panel' is the 3-up assembly panel of the main board made by panel.py (run that first); its BOM and CPL list
every copy, with copies 2 and 3 designated <ref>_2 and <ref>_3."""
import os, csv, subprocess, zipfile, shutil, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D
K = r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
HW = os.path.abspath(os.path.join(HERE, '..'))
BOARDS = {'main': ('main/solace_main.kicad_pcb', 4), 'endcap': ('endcap/solace_endcap.kicad_pcb', 2),
          'panel': ('panel/solace_main_panel.kicad_pcb', 4)}
PANEL_N = 3                               # copies on the panel (panel.N)


def run(*a):
    r = subprocess.run([K, *a], capture_output=True, text=True)
    if r.returncode not in (0, 5):        # 5 = DRC found violations (reported separately by drc.py)
        raise SystemExit(f'kicad-cli failed: {a}\n{r.stdout}\n{r.stderr}')
    return r.stdout


for name, (rel, nl) in BOARDS.items():
    pcb = os.path.join(HW, rel)
    out = os.path.join(HW, 'fab', name)
    shutil.rmtree(out, ignore_errors=True)
    g = os.path.join(out, 'gerber')
    os.makedirs(g)
    # zones are filled and saved by the DRC run, so the Gerbers always carry fresh pours
    run('pcb', 'drc', '--refill-zones', '--save-board', '--output', os.path.join(out, 'drc.rpt'), pcb)
    cu = ['F.Cu'] + (['In1.Cu', 'In2.Cu'] if nl == 4 else []) + ['B.Cu']
    layers = cu + ['F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'F.Mask', 'B.Mask', 'Edge.Cuts']
    run('pcb', 'export', 'gerbers', '--layers', ','.join(layers), '--subtract-soldermask', '--output', g, pcb)
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--excellon-units', 'mm',
        '--generate-map', '--map-format', 'pdf', '--output', g + os.sep, pcb)
    with zipfile.ZipFile(os.path.join(out, f'solace_{name}_gerber.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            if not f.endswith('.pdf'):
                z.write(os.path.join(g, f), f)
    # ---- CPL (JLC column names); KiCad rotations, check them in JLC's placement preview
    pos = os.path.join(out, 'pos_kicad.csv')
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'both', '--exclude-dnp', '--output', pos, pcb)
    rows = list(csv.DictReader(open(pos, encoding='utf-8')))
    with open(os.path.join(out, f'solace_{name}_cpl.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for r in rows:
            w.writerow([r['Ref'], r['PosX'] + 'mm', r['PosY'] + 'mm', 'Top' if r['Side'] == 'top' else 'Bottom', r['Rot']])
    placed = {r['Ref'] for r in rows}
    # ---- BOM, grouped by value + footprint + LCSC part
    grp = collections.OrderedDict()
    src = 'main' if name == 'panel' else name
    for ref, p in D.PARTS.items():
        if p.board != src or not p.fitted:
            continue
        refs = [ref] + ([f'{ref}_{i}' for i in range(2, PANEL_N + 1)] if name == 'panel' else [])
        grp.setdefault((p.value, p.fp.split(':')[1], p.lcsc, p.mpn), []).extend(refs)
    bom_refs = set()
    with open(os.path.join(out, f'solace_{name}_bom.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #', 'Qty', 'MPN'])
        for (val, fp, lcsc, mpn), refs in grp.items():
            w.writerow([val, ','.join(refs), fp, lcsc, len(refs), mpn])
            bom_refs |= set(refs)
    missing_lcsc = [r for (v, fp, l, m), rs in grp.items() if not l for r in rs]
    print(f'{name}: {len(layers)} gerber layers, BOM {len(bom_refs)} parts in {len(grp)} lines, CPL {len(placed)};',
          'BOM-only', sorted(bom_refs - placed), 'CPL-only', sorted(placed - bom_refs), 'no LCSC', missing_lcsc)
