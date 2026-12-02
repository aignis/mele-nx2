"""Read-only F1a input delta against accepted F0/T1985, using actual map providers.
Run only after E2 supplies definitive verification.json with link/check_nro PASS.
Usage: python3 compare.py --map candidate.map --out evidence-directory
"""
from pathlib import Path
import argparse,json,hashlib,collections
from archive import members
R=Path('/mnt/v/masseffect/me1-sw2')
def load(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--map',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
 parent=R/'out/t1980-f0';receipt=load(parent/'isa-t1985.json');assert receipt['status']=='PASS_ISA_ONLY'
 assert sha(parent/'F0-base133-ME1.map')==receipt['artifacts']['F0-base133-ME1.map']
 idx=load(parent/'link-index.json');assert sha(parent/'link-index.json')==receipt['link_index_sha256']
 inp=load(parent/'isa-evidence-t1985/input-preservation.json')
 hashes=dict(idx['corpus']);hashes.update({str(R/u['selected_artifact']):u['selected_sha256'] for u in idx['units'] if u['group']=='runtime'})
 hashes.update({x['path']:x['sha256'] for x in inp['external_archives']+inp['CRT']})
 old=[x[5:] for x in idx['LOAD_inventory']];new=[x[5:].strip() for x in a.map.read_text().splitlines() if x.startswith('LOAD ')]
 assert len(new)==len(old)==554,('LOAD inventory changed; inspect explicitly',len(new),len(old))
 rows=[];seen=set();renderer_base={u['unit']:u['selected_sha256'] for u in idx['units'] if u['group']=='renderer'}
 for before,after in zip(old,new):
  if before=='linker stubs':assert after==before;continue
  assert Path(before).name==Path(after).name or (Path(before).name=='bare_dispatch_guest.o' and Path(after).name=='t1977-bare_dispatch_guest.o'),('Input order/provider changed',before,after)
  if after in seen:continue
  seen.add(after);h=sha(after)
  if Path(before).name=='libvideocore.a':
   actual=members(after);assert set(actual)==set(renderer_base)
   delta=[dict(member=n,sha256=hashlib.sha256(b).hexdigest(),baseline_sha256=renderer_base[n]) for n,b in actual.items() if hashlib.sha256(b).hexdigest()!=renderer_base[n]]
   rows.append(dict(kind='renderer_archive',path=after,sha256=h,preserved_members=len(actual)-len(delta),changed_members=delta));continue
  expected=hashes[before]
  row=dict(kind='archive' if after.endswith('.a') else 'object_or_script',baseline=before,path=after,sha256=h,baseline_sha256=expected,equal_F0=h==expected)
  if h!=expected and after.endswith('.a'):
   assert sha(before)==expected,'Baseline archive no longer preserved'
   bm=members(before);am=members(after)
   row['changed_members']=[dict(member=n,removed=n not in am,sha256=hashlib.sha256(am[n]).hexdigest() if n in am else None) for n in sorted(set(bm)|set(am)) if bm.get(n)!=am.get(n)]
  rows.append(row)
 a.out.mkdir(parents=True,exist_ok=True)
 result=dict(task='T1995',status='INPUT_DELTA_ONLY_NO_ISA_VERDICT',F0_receipt_sha256=sha(parent/'isa-t1985.json'),candidate_map_sha256=sha(a.map),ordered_LOAD_count=len(new),inputs=rows,changed_direct_inputs=sum(x.get('equal_F0') is False for x in rows),limits=['Final ELF/NRO hashes, mapping, guards, patches, changed input executable contributions and global zero-pf_bridge gate required before ISA-only verdict.','Unchanged input ISA may be inherited only by exact recorded hash; renderer inheritance uses exact member hashes.'])
 (a.out/'input-delta.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['changed_direct_inputs'])
if __name__=='__main__':main()
