"""Extract resolution/dimension observations locally; original collection remains intact."""
from pathlib import Path
import sys,json,hashlib
source=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
assert source!=out and source not in out.parents
out.mkdir(parents=True,exist_ok=False)
resolution=[];dimensions=[];overlay=[];inventory=[]
for p in sorted(source.rglob('*')):
 if not p.is_file() or p.suffix.lower() not in ('.log','.txt'):continue
 data=p.read_bytes();inventory.append(dict(path=str(p.relative_to(source)),sha256=hashlib.sha256(data).hexdigest()))
 for n,line in enumerate(data.decode('utf-8',errors='replace').splitlines(),1):
  row=f'{p.relative_to(source)}:{n}: {line}\n'
  if 'RESOLUTION ' in line or 'T672 CONFIG' in line:resolution.append(row)
  if 'T633 ' in line:dimensions.append(row)
  if p.name=='overlay.log':overlay.append(row)
for name,rows in [('resolution.log',resolution),('dimensions-T633.log',dimensions),('overlay.log',overlay)]: (out/name).write_text(''.join(rows),encoding='utf-8')
(out/'extraction.json').write_text(json.dumps(dict(source=str(source),inputs=inventory,resolution_lines=len(resolution),dimension_lines=len(dimensions),overlay_lines=len(overlay),acceptance='Not evaluated; missing records require investigation; no dimension inferred from config'),indent=2)+'\n')
print(f'Extracted resolution={len(resolution)} dimensions={len(dimensions)} overlay={len(overlay)}')
