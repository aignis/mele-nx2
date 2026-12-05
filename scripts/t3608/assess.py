"""Read-only closure of T3608. Does not execute banks or build a candidate.
python scripts/t3608/assess.py --root V:/masseffect/me1-sw2
"""
import argparse,hashlib,json,subprocess,datetime
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--root',default='V:/masseffect/me1-sw2');a=ap.parse_args()
R=Path(a.root);O=R/'out/t3608';O.mkdir(exist_ok=True)
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda p:json.loads(p.read_text(encoding='utf-8'))
blob=lambda c,p:subprocess.check_output(['git','-C',str(R),'show',c+':'+p])
prior=J(R/'out/t3604/analysis.json');contract=(R/'out/t3604/contract.json').read_bytes()
assert H(contract)==prior['contract_sha256']
assert json.loads(blob('f769353f','scripts/t3604/contract.json'))==json.loads(contract)
assert prior['status']=='ROOT_OWNERSHIP_PROVEN_GENERAL_EARLY_RETURN_NOT_PROVEN'
assert prior['ticket_envelope_ms_per_presentation']==61.3722304
paths={};sources=[]
for e in prior['actual_selected_sources']:
 b=blob(e['commit'],e['path']);assert H(b)==e['source_sha256'];paths[e['path']]=b.decode()
 sources.append(dict(commit=e['commit'],path=e['path'],sha256=H(b),member=e.get('member')))
for e in J(R/'out/t3603/analysis.json')['historical_sources']:
 if e.get('source_path')=='renderer/base133/layers/01/backend.cpp':
  b=blob(e['source_commit'],e['source_path']);assert H(b)==e['source_sha256'];paths[e['source_path']]=b.decode()
  sources.append(dict(commit=e['source_commit'],path=e['source_path'],sha256=H(b),kind='exact_backend_source_continuity_verified_T3603'))
# Existing predicates actually inspected; assertions locate the capabilities, not a proof of safety.
checks=[('renderer/base133/layers/01/t2004_owned_submit.h',['batch.owner=std::shared_ptr<void>(owner,release)','batches.pop_front()','gpu.IsSubmitComplete']),('runtime/switch/source/lift_videocore_bridge.c',['LOCK();','bridge_capture_words','lift_vc_present']),('renderer/base133/layers/01/backend.cpp',['ApiLock lock(api_mutex)','c.wait_pending(measurement)','c.gpu->WaitGpuIdle()','c.presents.Acquire']),('renderer/base133/base/video_core/amdgpu/liverpool.h',['cp_stopped || (num_submits == 0','std::this_thread::get_id() == gpu_id','sem.acquire()']),('renderer/base133/layers/01/buffer_cache.cpp',['T1285::Untouched','++T1285::counts.excluded','++T1285::counts.pressure','slot_buffers[imported_ids.at(this)]','T351::QueueFlush']),('renderer/base133/layers/01/t1285_snapshot.h',['inline bool enabled{}, frozen{}, consumer{}, uncertain{}','bool Untouched','!uncertain','writes.size() >= 4096'])]
refs=[]
for p,terms in checks:
 s=paths[p]
 for term in terms:
  hits=[i+1 for i,l in enumerate(s.splitlines()) if term in l];assert hits,(p,term)
  refs.append(dict(path=p,term=term,lines=hits))
# Reuse historical ASC coverage by exact bytes; no compiler/fixture launched.
banks=[]
for e in prior['prior_banks']:
 p=R/e['path'];assert H(p.read_bytes())==e['sha256'];banks.append(e)
for p in ['out/t3522/cross_queue.py','out/t3522/worker-bank.json','out/t3519/worker-bank.json']:
 b=(R/p).read_bytes();banks.append(dict(path=p,sha256=H(b),executed=False))
assert J(R/'out/t3522/worker-bank.json')['status']=='PASS'
fixture_path='scripts/t2004/worker_bank.py';fixture=blob('integration/me1',fixture_path)
for term in [b'partial publication',b'nested coroutine cancellation',b'join-before-owner-release']:assert term in fixture
banks.append(dict(path=fixture_path,sha256=H(fixture),kind='available_fixture_not_executed'))
decision=J(Path(__file__).with_name('decision.json'))
assert len(decision['four_cycle_disposition'])==4
assert decision['bound']['ticket_envelope_ms_per_presentation']==prior['ticket_envelope_ms_per_presentation']
now=datetime.datetime.now(datetime.timezone.utc)
out=dict(task='T3608',status=decision['status'],closed_utc=now.isoformat(),deadline_utc='2026-12-05T14:44:00+00:00',closed_before_deadline=now<datetime.datetime(2026,12,5,14,44,tzinfo=datetime.timezone.utc),decision_sha256=H(Path(__file__).with_name('decision.json').read_bytes()),prior_analysis_sha256=H((R/'out/t3604/analysis.json').read_bytes()),sources=sources,predicate_source_references=refs,reused_banks=banks,production_modified=False,compiled=False,new_tests_run=False,cp_repair_untouched=True)
assert out['closed_before_deadline'],'deadline exceeded; stop further analysis'
(O/'analysis.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
(O/'decision.json').write_bytes(Path(__file__).with_name('decision.json').read_bytes())
print('PASS source/predicate and historical-evidence identity checks; no new candidate or directed-test PASS')
print('No proven useful gate; memory residual requires explicit experimental risk decision. Closed before deadline.')
