"""Bind T2472 delta and expanded T2477 tests to accepted T2592 source bodies."""
from pathlib import Path
import subprocess,hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2747');r=O/'bank';r.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];git=lambda *a:subprocess.check_output([*G,*a]);sha=lambda b:hashlib.sha256(b).hexdigest()
head=git('rev-parse','e1/t2747-semaphore-id').decode().strip();base='3b45eac5f4ad5e00436fb2296fb6a3b77791cdc2'
bodies={};records={}
for label,c in [('baseline',base),('candidate',head)]:
 data=git('show',c+':runtime/switch/source/lift_threads.c');s=data.decode();body=s[s.index('#define SEMA_MAX'):s.index('/* Generic read-loop',s.index('#define SEMA_MAX'))]
 bodies[label]=body
 if label=='baseline':body='static LiftCond sema_changed;\nstatic int sema_cond_ready;\n'+body
 body=body.replace('sema_add_waiter(id,&w);','sema_add_waiter(id,&w); bank_enqueue(&w,id);').replace('w->result=SCE_SEMA_OK;granted++;','w->result=SCE_SEMA_OK;bank_grant(w);granted++;')
 (r/(label+'.inc')).write_text(body);records[label]=dict(commit=c,source_sha256=sha(data),body_sha256=sha(bodies[label].encode()),extraction_sha256=sha(body.encode()))
native=git('show','67a98c2b:scripts/t2039/lift_threads.c');s=native.decode();assert s[s.index('#define SEMA_MAX'):s.index('/* Generic read-loop',s.index('#define SEMA_MAX'))]==bodies['baseline']
# Reuse T2472 exact implementation delta, no ancestry merge.
expected=git('diff','8915d169^','8915d169','--','runtime/switch/source/lift_threads.c');actual=git('diff',base,head,'--','runtime/switch/source/lift_threads.c')
def hunks(b):return [l for l in b.splitlines() if l[:1] in [b'+',b'-'] and l[:3] not in [b'+++',b'---']]
assert hunks(expected)==hunks(actual),'Only exact T2472 delta allowed'
for n in ['bank.c','provider.h','run.py','mutants.py']:
 data=git('show','dbcc609c:scripts/t2477/'+n);text=data.decode().replace('/out/t2477/bank','/out/t2747/bank').replace('/tmp/me1-build/t2477-semaphore-bank','/tmp/me1-build/t2747-bank');(r/n).write_text(text)
(r/'generation.json').write_text(json.dumps(dict(task='T2747',sources=records,native_source_commit='67a98c2b',native_source_sha256=sha(native),native_semaphore_body_equals_baseline=True,delta='Exact T2472 patch only',bank_commit='dbcc609c',adapters=['enqueue/grant observer','pthread provider','WG disabled','scripted clock']),indent=2));print('GENERATED_EXACT_DELTA_AND_BANK')
