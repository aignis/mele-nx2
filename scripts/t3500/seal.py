"""Bind T3495 incremental verdict to final T3490 NRO bytes; never builds."""
from pathlib import Path
import sys,json,hashlib,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t3490';O=R/'out/t3500';O.mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
expected='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee'
vpath=R/'out/t3495/verdict.json';v=json.loads(vpath.read_text());assert v['status']=='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA' and v['nro_sha256']==expected
for f in v['artifacts']:assert sha(f['path'])==f['sha256']
selection=C/'link-selection.json';assert sha(selection).startswith('8f5e6244')
d=json.loads(selection.read_text())
for path,h in d['selected']['switch'].items():assert sha(path)==h
nro=C/'T3490-BLACKBOX-AUTO-ME1.nro';assert sha(nro)==expected
image=nro.read_bytes();assert image[0x10:0x14]==b'NRO0';textoff,textsize=struct.unpack_from('<II',image,0x20)
elf,_,_,ph=read(C/'switch-nx2.elf');spans=0;total=0;cached=0
for row in v['audited']:
 for key in ['input_proof','linked_proof']:
  proof=row[key];assert proof and sha(proof['report'])==proof['sha256']
  result=json.loads(Path(proof['report']).read_text());assert not result['prohibited'] and not result['observed_sme_sve']
 if 't3443/' in row['input_proof']['report']:cached+=1
 for s in row['spans']:
  a,z=s['address'],s['bytes'];assert textoff<=a and a+z<=textoff+textsize
  seg=next(p for p in ph if p[0]==1 and p[1]&1 and p[3]<=a and a+z<=p[3]+p[5])
  assert image[a:a+z]==elf[seg[2]+a-seg[3]:seg[2]+a-seg[3]+z],(row['input'],s)
  spans+=1;total+=z
assert len(v['audited'])==12
result=dict(task='T3500',status='PASS_INCREMENTAL_INPUT_AND_LINKED_ISA_NRO_BYTES_VERIFIED',nro_sha256=expected,selection_sha256=sha(selection),verdict_path=str(vpath),verdict_sha256=sha(vpath),map_sha256=sha(C/'switch.map'),elf_sha256=sha(C/'switch-nx2.elf'),check_nro_sha256=sha(C/'check_nro.log'),audited_objects=12,executable_spans=spans,executable_bytes=total,input_proofs_reused_blackbox=cached,new_input_proofs=12-cached,inherited_archive_members=len(v['retained_archive_members']),unchanged_loads=v['unchanged_loads'],control_nro_sha256=v['parent_nro_sha256'],coverage='All changed retained executable sections matched directly against final NRO text bytes and scanned after relocation. Unchanged LOADs and exact archive members inherit T3265 control boundary. Blackbox input proofs reused only by SHA256; linked proofs regenerated.',limits=v['limits'],candidate_rebuilt=False)
(O/'receipt.json').write_text(json.dumps(result,indent=2))
(W/'scripts/t3500/receipt.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
