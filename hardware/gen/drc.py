"""Run KiCad DRC on the main board and summarise in case coordinates.
usage: drc.py [ylo yhi]   (only report items inside that y band; unconnected counted per net)"""
import json, subprocess, sys, collections, os
K = r'C:/Program Files/KiCad/10.0/bin/kicad-cli.exe'
PCB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'main', 'solace_main.kicad_pcb')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drc.json')
subprocess.run([K, 'pcb', 'drc', '--severity-all', '--schematic-parity', '--refill-zones', '--save-board', '--format', 'json', '--units', 'mm',
                '--output', OUT, PCB], capture_output=True)
d = json.load(open(OUT))
ylo, yhi = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (-1e9, 1e9)
SKIP = {'silk_overlap', 'silk_over_copper', 'silk_edge_clearance', 'nonmirrored_text_on_back_layer', 'text_height',
        'text_thickness', 'lib_footprint_mismatch', 'lib_footprint_issues'}
def cc(p):
    return (round(p['x'] - 111, 2), round(192 - p['y'], 2))
cnt = collections.Counter()
for v in d['violations']:
    if v['type'] in SKIP:
        continue
    ps = [cc(i['pos']) for i in v['items']]
    cnt[v['type']] += 1
    if any(ylo <= p[1] <= yhi for p in ps):
        print(f"{v['type']:24s}", ' | '.join(f"{i['description'][:70]} @{cc(i['pos'])}" for i in v['items']))
un = collections.Counter()
for v in d.get('unconnected_items', []):
    ps = [cc(i['pos']) for i in v['items']]
    if any(ylo <= p[1] <= yhi for p in ps):
        un[v['items'][0]['description'].split('[')[-1].split(']')[0] if '[' in v['items'][0]['description'] else '?'] += 1
print('totals', dict(cnt), 'unconnected', len(d.get('unconnected_items', [])))
print('unconnected in band by net:', dict(un.most_common(60)))
for v in d.get('schematic_parity', [])[:20]:
    print('parity', v['type'], v['items'][0]['description'][:80])
