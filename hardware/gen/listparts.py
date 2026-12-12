import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
for r, p in D.PARTS.items():
    if p.board != 'main':
        continue
    if len(p.pins) <= 2:
        print(f'{r:5} {p.value:8} {p.fp.split(":")[1][:10]:10} ' + ' / '.join(str(p.conn[k[0]]) for k in p.pins))
    else:
        print(f'{r:5} {p.value:20} IC')
