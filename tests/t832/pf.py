"""Harden PF parser without replacing any delivered 74 input/output."""
from pathlib import Path
import sys,json,hashlib,concurrent.futures
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'tools'))
from pf_dead import rewrite_pf,PARITY,HELPER,STORE
writer='\n'.join(PARITY+HELPER+[STORE])+'\n'
# A normal dead writer is eliminated before the second writer. All opaque cases retain it.
end=writer+'ldrb w0,[x6,#0x9c]\nmov x4,#0\nmov x6,#0\nmov x16,#0\nret\n'
pre='_fn_0x1:\n'+writer
controls=['.inst 0xd503201f','.byte 1','.include "x.s"','.rept 1\nnop\n.endr','.section .text','.unknown','.macro m\nnop\n.endm','.if 1\nnop\n.endif','.word 0','.globl x; nop','mov x0,x1; mrs x1,nzcv']
assert rewrite_pf(pre+end)[1]
for opaque in controls:
 text=pre+opaque+'\n'+end;_,audit=rewrite_pf(text)
 assert not audit,opaque
base=Path('/home/icasula/e1-t796-pf/out/t796');rows=json.loads((base/'corpus-manifest.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def one(row):
 src=Path(row['input']);dst=Path(row['output'])
 assert sha(src)==row['input_sha256'];assert sha(dst)==row['output_sha256']
 new,audit=rewrite_pf(src.read_text());assert new==dst.read_text(),src.name
 assert len(audit)==len(row['deletions']),src.name
 return {'name':src.name,'sha256':hashlib.sha256(new.encode()).hexdigest(),'deletions':len(audit)}
with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:results=list(pool.map(one,rows))
o=r/'out/t832';o.mkdir(parents=True,exist_ok=True)
(o/'pf74-unchanged.json').write_text(json.dumps({'pass':True,'regressions':len(controls),'sources':results,'delivered74_not_modified':True},indent=2))
print('PF HARDEN PASS',len(controls),'regressions; 74 identical',len(results),'sources')
