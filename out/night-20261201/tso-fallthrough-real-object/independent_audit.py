"""Independent GNU relocation decode and hash-only reuse of the T1881 bank."""
from pathlib import Path
import subprocess,json,re,hashlib,collections
D=Path(__file__).resolve().parent;ROOT=D.parents[2];N=D.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
v=json.loads((D/'verification.json').read_text());o=Path(v['on']['path']);assert sha(o)==v['on']['sha256']
ns={};exec((N/'tso-fallthrough-real-site/analyze.py').read_text().split('src=Path(')[0],ns);e=ns['ELF'](o);decoder=v['validation']['independent_decoder']['path'];assert sha(decoder)==v['validation']['independent_decoder']['sha256']
s=subprocess.check_output([decoder,'-r',str(o)]).decode();rows=[];section=None
for l in s.splitlines():
 m=re.match(r'RELOCATION RECORDS FOR \[(.+)\]:',l)
 if m:section=m[1]
 m=re.match(r'([0-9a-f]+)\s+(R_AARCH64_\w+)\s+(.+)',l)
 if m:rows.append((section,int(m[1],16),m[2],m[3].strip()))
expected=[]
for r in e.rel:
 assert r['type'] in [282,283]
 target=r['symbol']
 if r['addend']:target+=('+' if r['addend']>0 else '-')+'0x'+format(abs(r['addend']),'016x')
 expected.append((r['section'],r['offset'],'R_AARCH64_'+('CALL26' if r['type']==283 else 'JUMP26'),target))
assert rows==expected
b=json.loads((N/'tso-fallthrough-bank/verification.json').read_text());bp=ROOT/b['artifact']['path'];assert sha(bp)==b['artifact']['sha256'];assert b['status']=='PASS_ISOLATED_AARCH64_BANK_BOUNDED'
r=dict(status='PASS_INDEPENDENT_RELOCATIONS_AND_BANK_HASH',object_sha256=sha(o),GNU_decoder_sha256=sha(decoder),relocations=len(rows),relocation_types=dict(collections.Counter(x[2] for x in rows)),bank=dict(path=str(bp.relative_to(ROOT)),sha256=sha(bp),receipt_sha256=sha(N/'tso-fallthrough-bank/verification.json'),rerun=False),scope='GNU objdump -r checked every emitted object relocation against independent ELF parser. No linking, execution or game-state synthesis.')
(D/'independent-audit.json').write_text(json.dumps(r,indent=2)+'\n');v['independent_audit']=r;v['prototype_attempts']=dict(first_assembly='Produced by generator47d3065358e8; validation parser rejected GNU commentary; no emitted-code change',accepted_assembly_generator='98112dfe1664971a259c66de2e7ac026b4d111d9',retry_changes='Decoder strips // comments; unique output object per generator commit; existing objects preserved')
v['evidence']={str((D/n).relative_to(ROOT)):sha(D/n) for n in ['generate.py','single-site.patch','emitted-remap.json','decoded-edges.json','independent_audit.py','independent-audit.json']};(D/'verification.json').write_text(json.dumps(v,indent=2)+'\n');print(json.dumps(r))
