from pathlib import Path
import json,hashlib,struct,subprocess,re
import sys
O=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ref=O.parent/'126-jumptable-savedata-prepared'
identity=json.loads((ref/'identity-effective.json').read_text())
intact=[]
for src,h in identity['corpus'].items():
 p=Path(src);assert sha(p)==h,(src,h);intact.append(dict(path=src,sha256=h,bytes=p.stat().st_size))
(O/'intact-objects.json').write_text(json.dumps(intact,indent=2))
for r in json.loads((O/'source-hashes.json').read_text()):assert sha(Path(r['source']))==r['sha256']
rows=[json.loads(l) for l in (O/'functions.jsonl').open()];assert len(rows)==70119;assert not any(r['Error'] for r in rows)
byfn={r['Entry']:r for r in rows};gaps=json.loads((O/'dispatch-gaps.json').read_text());img=O.parent/'126-cpu-jumptable/guest_image.bin';g=img.read_bytes();assert sha(img)=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
# These finite domains follow the actual unsigned guard or the two 16-bit shifts.
proofs={0x76920:(0x1d04728,0x77002,5),0x5c5690:(0x1d36b4c,0x5c5cca,8),0x13352e0:(0x1d69944,0x133572a,3)}
assert {((a>>15)+2*(b>>15)) for a in range(65536) for b in (0,32767,32768,65535)}==set(range(4))
rejected=[]
for r in gaps:
 fn=int(r['function'],16);bound=byfn[fn]['Ceiling'];assert byfn[fn]['Unwind']['Start']==fn
 for a in r['targets']:
  t=int(a,16)
  if not fn<=t<bound:reason='outside exact guest unwind extent';indices=[]
  else:
   table,pc,maximum=proofs[fn];assert pc==int(r['jump'],16)
   indices=[i for i in range(32) if table+struct.unpack_from('<i',g,table+4*i)[0]==t];assert indices and min(indices)>maximum,(r,indices)
   valid={table+struct.unpack_from('<i',g,table+4*i)[0] for i in range(maximum+1)};assert valid<=set(map(lambda a:int(a,16),r['old']))
   reason='table overread: unreachable index beyond actual guest domain'
  rejected.append(dict(function=hex(fn),jump=r['jump'],target=a,reason=reason,indices=indices,ceiling=hex(bound)))
assert len(rejected)==37
(O/'rejected-targets.json').write_text(json.dumps(rejected,indent=2))
# Preserve independent decoding of real guest bytes establishing guards and index arithmetic.
ranges=[(0x76fdb,0x77004),(0x5c5c92,0x5c5ccc),(0x133566f,0x13356cc)]
with (O/'guest-evidence.dis').open('w') as f:
 for lo,hi in ranges:
  r=subprocess.run(['objdump','-D','-b','binary','-m','i386:x86-64',f'--start-address={lo}',f'--stop-address={hi}',str(img)],text=True,capture_output=True,check=True);f.write(r.stdout)
counts=json.loads((O/'per-jump-counts.json').read_text())
summary=dict(functions=len(rows),unwind_functions=sum(r['Bounds']=='unwind extent' for r in rows),indirect_sites=9889,recovered_sites=len(counts),recovered_target_relations=sum(r['recovered'] for r in counts),raw_missing_relations=len(rejected),outside_extent=sum('outside' in r['reason'] for r in rejected),unreachable_indices=sum(bool(r['indices']) for r in rejected),additional_proven_targets=0,changed_functions=[],changed_objects=[],intact_objects=len(intact),decode_errors=0,capped_functions=[hex(r['Entry']) for r in rows if r['Cap']],total_coverage_claimed=False)
(O/'result.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))
