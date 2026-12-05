"""Pin narrow experimental delta and retained directed evidence; never a sync PASS."""
from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3537';G=['git','--git-dir='+str(R/'.git')];C='d38ba546afb7abd8b84d99fa75f1764d71d250fd';BASE='a4bee97efd698fe5cb98cd54da61a262ca40d6dd';GP='renderer/base133/layers/01/backend.cpp';sha=lambda b:hashlib.sha256(b).hexdigest()
a=subprocess.check_output(G+['show',BASE+':'+GP]);b=subprocess.check_output(G+['show',C+':'+GP]);x=b'c.wait_pending(measurement);measurement.WaitGpu([&]{c.gpu->WaitGpuIdle();});measurement.stage=4;';y=b'c.wait_pending(measurement);/* T3537/#882 experimental: global present CP drain omitted; ASC risk accepted. */measurement.stage=4;';assert a.count(x)==1 and a.replace(x,y)==b
# These resource paths are byte-identical; only global present drain is omitted.
checks=['c.presents.Acquire([&](u64 tick){run_on_gpu(c,[&]{c.scheduler->Wait(tick);});});','submit.AddWait(swapchain.GetImageAcquiredSemaphore(),0);','if(t488_present_requires_finish(','scheduler.Finish(); c.presents.Drained();','gpu->WaitGpuIdle();','callbacks_done->acquire();']
for t in checks:assert a.count(t.encode())==b.count(t.encode()) if t!='gpu->WaitGpuIdle();' else a.count(t.encode())==b.count(t.encode())+1
frozen={}
for gp in ['renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/base/video_core/amdgpu/liverpool.h','renderer/base133/layers/09/liverpool.cpp','renderer/base133/layers/10/vk_scheduler.cpp']:
 frozen[gp]=sha(subprocess.check_output(G+['show',BASE+':'+gp]))
# Directed worker bank already exercises real unchanged production methods with controlled PM4.
evidence={}
for root,names in [('t3352/owners',['bank.json','worker-bank.json']),('t3522',['worker-bank.json','worker-0.log','worker-1.log'])]:
 for n in names:
  p=R/'out'/root/n;data=p.read_bytes();evidence[str(p)]=sha(data)
  if n.endswith('.json'):assert json.loads(data)['status']=='PASS'
text='\n'.join((R/'out/t3522'/n).read_text()for n in ['worker-0.log','worker-1.log']);assert 'global drain closes writer' in text
r=dict(task='T3537',status='EXACT_DELTA_AND_RETAINED_TEST_EVIDENCE_VERIFIED_KNOWN_ASC_FAILURE_ACCEPTED',source_commit=C,baseline_backend=BASE,source_sha256=sha(b),single_delta=True,retained_paths=checks,unchanged_control_method_sources=frozen,evidence=evidence,synchronization_pass=False,known_failure='Production-worker counterexample consumes/releases before suspended ASC completes under ticket-only; F4 retained drain closes it. #882 accepts this experimental risk, not correctness equivalence.',no_test_duplication=True,limits='Checks narrow source delta and reuses hashed owner/worker directed results. No real GPU or physical image correctness claimed; final review/ISA/check_nro on E2 final link mandatory.')
(O/'directed.json').write_text(json.dumps(r,indent=2));print(r['status'])
