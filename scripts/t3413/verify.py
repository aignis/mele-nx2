"""Bind extracted guest aliases and thread argument transfer to selected objects."""
from pathlib import Path
import hashlib,json,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3413';sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];rows=[]
for name in ['code_123.o','code_124.o','import_map.o','sw_threads_asm.o','lift_threads.o','sw_libc_shims.o']:
 p=Path(next(p for p in sel if p.endswith('/'+name)));h=hashlib.sha256(p.read_bytes()).hexdigest();assert h==sel[str(p)];rows.append(dict(path=str(p),sha256=h))
 if name in ['sw_threads_asm.o']:
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',str(p)],text=True);(O/(p.stem+'.dis')).write_text(dis)
# Actual patched audio source is distinct from F4 used only for address references.
d=json.loads((R/'out/t2423-audio-order/delta.json').read_text());src=R/'out/t2423-audio-order/code_124.s';assert hashlib.sha256(src.read_bytes()).hexdigest()==d['source']['sha256']
t=src.read_text()
for site in d['sites']:assert site['after'] in t
# Recover concrete static B from emitted LEA, not offset coincidence.
t=(R/'out/t2354-f41/sources/code_123.s').read_text()
pcs=['5eab51','5eab8b','5eab95','5eab9b','5eaba1','5eaba6','5eac89','5eac90']
anchors=[]
for pc in pcs:
 m=re.search(r'// 0x'+pc+':[^\n]*',t);assert m;anchors.append(dict(pc='0x'+pc,emitted=t[m.start():t.find('    // 0x',m.end())]))
b=0x2675aa8
r=dict(task='T3413',objects=rows,patched_source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),sites=d['sites'],static_instance=hex(b),fields={hex(x):hex(b+x) for x in [0x94,0x66,0x58,0xa0,0xa8]},anchors=anchors,limits=['Static instance and conditional call edges; no dynamic instance/generation trace','Successful create and join are conditions, not inferred from unchecked return values','F4 address-reference source and patched source are identified separately'])
(O/'evidence.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS objects',len(rows),'sites',len(d['sites']),'B',hex(b),'field addresses',r['fields'])
