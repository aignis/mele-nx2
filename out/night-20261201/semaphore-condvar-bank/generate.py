from pathlib import Path
import hashlib,json
r=Path(__file__).parent;src=r.parent/'semaphore-condvar-contract/lift_threads.c';s=src.read_text();frozen=hashlib.sha256(src.read_bytes()).hexdigest();assert frozen=='a1563c394545a3e59ca41f9f6797c4bf2993b7e290d30a9c6092085419e4e340'
a=s.index('#define SEMA_MAX');b=s.index('/* Generic read-loop',a);body=s[a:b]
# Observer hooks, shared by both variants; no return-value or grant-policy adapter.
body=body.replace('sema_add_waiter(id,&w);','sema_add_waiter(id,&w); bank_enqueue(&w,id);')
body=body.replace('w->result=SCE_SEMA_OK;granted++;','w->result=SCE_SEMA_OK;bank_grant(w);granted++;')
body=body.replace('int me1_sema_wait_ns(int id,uint64_t ns)', 'int me1_sema_wait_ns(int id,uint64_t ns)')
(r/'baseline.inc').write_text(body)
candidate=body.replace('static void sema_wake_all(void) { if(sema_cond_ready)lift_cond_broadcast(&sema_changed); }','static void sema_wake_all(int id) { if(bank_ready[id])lift_cond_broadcast(&bank_conditions[id]); }')
assert candidate!=body
candidate=candidate.replace('sema_wake_all();','sema_wake_all(id);').replace('lift_cond_ensure(&sema_changed,&sema_cond_ready)','lift_cond_ensure(&bank_conditions[id],&bank_ready[id])')
(r/'candidate.inc').write_text(candidate)
(r/'generation.json').write_text(json.dumps({'source_sha256':frozen,'source_commit':'dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707','extraction':'#define SEMA_MAX through before Generic read-loop comment','shared_adaptations':['bank_enqueue observer after sema_add_waiter','bank_grant observer after OK store'],'delta':['sema_wake_all takes id and selects stable bank_conditions[id]/bank_ready[id]','wait selects same per-id stable condition'],'unchanged':'global sema_lock; static slots1..511; count/queue/result/deadline/ID reuse bodies','provider':'provider.h pthread mutex/monotonic pthread cond, instrumentation, explicit delayed reacquire gate; no guest scheduler emulation','scope':'host source-level bank; inherited source-object provenance remains partial'},indent=2))
