"""Extract both existing references; does not edit production or generate a new lock implementation."""
from pathlib import Path
import subprocess,hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2477/bank');O.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];records={}
for name,commit in [('baseline','1951b322'),('candidate','75011fe0')]:
 data=subprocess.check_output([*G,'show',commit+':runtime/switch/source/lift_threads.c']);s=data.decode();a=s.index('#define SEMA_MAX');b=s.index('/* Generic read-loop',a);body=s[a:b]
 if name=='baseline':body='static LiftCond sema_changed;\nstatic int sema_cond_ready;\n'+body
 body=body.replace('sema_add_waiter(id,&w);','sema_add_waiter(id,&w); bank_enqueue(&w,id);').replace('w->result=SCE_SEMA_OK;granted++;','w->result=SCE_SEMA_OK;bank_grant(w);granted++;')
 (O/(name+'.inc')).write_text(body);records[name]=dict(commit=subprocess.check_output([*G,'rev-parse',commit],text=True).strip(),source_sha256=hashlib.sha256(data).hexdigest(),extraction_sha256=hashlib.sha256(body.encode()).hexdigest())
bank_commit=subprocess.check_output([*G,'rev-parse','e1/t2477-semaphore-lock-bank'],text=True).strip()
for n in ['bank.c','provider.h']:
 data=subprocess.check_output([*G,'show',bank_commit+':scripts/t2477/'+n]);assert (W/'scripts/t2477'/n).read_bytes().replace(b'\r\n',b'\n')==data;(O/n).write_bytes(data)
(O/'generation.json').write_text(json.dumps(dict(task='T2477',bank_commit=bank_commit,references=records,production_modified=False,adapters=['T2472 pthread provider, trace no-ops, WG disabled','observers have independent mutex; metrics atomic for future separate object locks','bank_object_lock/unlock adapter currently global in both references; must match future object lock selection']),indent=2))
