"""List unconnected pairs from the last drc.json.  usage: uncon.py ylo yhi [net]"""
import json, sys, os
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'drc.json')))
ylo, yhi = float(sys.argv[1]), float(sys.argv[2]); net = sys.argv[3] if len(sys.argv) > 3 else None
cc = lambda p: (round(p['x'] - 111, 2), round(192 - p['y'], 2))
for v in d.get('unconnected_items', []):
    ps = [cc(i['pos']) for i in v['items']]
    if not any(ylo <= p[1] <= yhi for p in ps):
        continue
    if net and f'[{net}]' not in v['items'][0]['description']:
        continue
    print(' | '.join(f"{i['description'][:50]} @{cc(i['pos'])}" for i in v['items']))
