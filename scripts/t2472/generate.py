"""T1876 bank rebound to actual T2472 production bodies; only observer adapters."""
from pathlib import Path
import subprocess,hashlib,json
W=Path(__file__).resolve().parents[2]
O=Path('/mnt/v/masseffect/me1-sw2/out/t2472/bank');O.mkdir(parents=True,exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
base=subprocess.check_output([*G,'show','756caf45:runtime/switch/source/lift_threads.c'])
head=subprocess.check_output([*G,'rev-parse','e1/t2472-semaphore-condvars'],text=True).strip()
current=subprocess.check_output([*G,'show',head+':runtime/switch/source/lift_threads.c'])
assert (W/'runtime/switch/source/lift_threads.c').read_bytes().replace(b'\r\n',b'\n')==current
records={}
for name,data in [('baseline',base),('candidate',current)]:
 s=data.decode();a=s.index('#define SEMA_MAX');b=s.index('/* Generic read-loop',a);body=s[a:b]
 if name=='baseline':body='static LiftCond sema_changed;\nstatic int sema_cond_ready;\n'+body
 body=body.replace('sema_add_waiter(id,&w);','sema_add_waiter(id,&w); bank_enqueue(&w,id);').replace('w->result=SCE_SEMA_OK;granted++;','w->result=SCE_SEMA_OK;bank_grant(w);granted++;')
 (O/(name+'.inc')).write_text(body)
 records[name]={'source_sha256':sha(data),'extraction_sha256':sha(body.encode())}
for n in ['bank.c','provider.h']:(O/n).write_bytes((W/'scripts/t2472'/n).read_bytes())
(O/'generation.json').write_text(json.dumps({'base_commit':'756caf45','candidate_commit':subprocess.check_output([*G,'rev-parse','e1/t2472-semaphore-condvars'],text=True).strip(),'sources':records,'adapters':['enqueue/grant observers','TLS context and scripted clock','trace no-ops; WG disabled','pthread provider plus delayed return gate'],'extraction':'#define SEMA_MAX to Generic read-loop; unchanged semaphore API bodies'},indent=2))
