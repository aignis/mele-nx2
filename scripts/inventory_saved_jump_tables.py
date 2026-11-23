"""Inventory saved local-dispatch metadata, independent of the Go recovery adapter."""
import argparse,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('sources',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();rows=[]
for source in sorted(a.sources.glob('*.s')):
 fn=site=None;targets=[]
 for line in source.read_text().splitlines():
  m=re.match(r'_fn_0x([0-9a-f]+):',line)
  if m:fn=m[1]
  m=re.match(r'    // 0x([0-9a-f]+): ',line)
  if m:site=m[1];targets=[]
  m=re.match(r'    cbz x16, L_fn_0x([0-9a-f]+)_loc_0x([0-9a-f]+)$',line)
  if m:targets.append(m.groups())
  m=re.match(r'L_fn_0x([0-9a-f]+)_not_local_0x([0-9a-f]+):$',line)
  if m:
   assert (fn,site)==m.groups() and targets and all(t[0]==fn for t in targets),(source,fn,site)
   rows.append({'chunk':source.stem,'fn':fn,'site':site,'targets':[t[1] for t in targets]})
a.out.write_text(json.dumps(rows,indent=2)+'\n');print('SAVED_JUMP_TABLE_INVENTORY',len(rows),len({r['chunk'] for r in rows}))
