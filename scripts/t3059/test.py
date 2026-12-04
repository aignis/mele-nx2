"""Frozen production queue and timing hooks; inject each wait independently with diagnostics OFF."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,shutil,os
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(repo/'.git')];c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip();o=Path(sys.argv[2]);o.mkdir(parents=True,exist_ok=True);b=Path('/tmp/me1-build')/('t3059-'+o.name);r=b/'inputs';r.mkdir(parents=True,exist_ok=True)
paths=['runtime/switch/source/lift_frame_accounting.h','runtime/switch/source/lift_joint_capture.h','renderer/base133/layers/01/lift_vc_profile.h','renderer/base133/layers/01/t3077_admission.h','scripts/t3059','renderer/base133/layers/01/t2736_hooks.h','renderer/base133/layers/01/t3059_present.h','renderer/base133/layers/01/t2004_owned_submit.h','renderer/base133/layers/01/lift_videocore_abi.h','renderer/base133/layers/01/backend.cpp','renderer/base133/layers/01/t488_present_slots.h','renderer/base133/layers/01/t8_frame_profile.h','runtime/switch/source/lift_vc_profile.h','runtime/switch/source/lift_capture_exit.h']
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,*paths]))) as t:t.extractall(r,filter='data')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs={p:sha(r/p) for p in subprocess.check_output(g+['ls-tree','-r','--name-only',c,*paths],text=True).splitlines()}
for p,h in inputs.items():assert hashlib.sha256(subprocess.check_output(g+['show',c+':'+p])).hexdigest()==h
cmd=['clang++-19','-std=c++23','-O2','-pthread','-I'+str(r/'renderer/base133/layers/01'),'-I'+str(r/'runtime/switch/source'),str(r/'scripts/t3059/fixture.cpp'),'-o',str(b/'fixture')];p=subprocess.run(cmd,capture_output=True,text=True);(o/'compile.log').write_text(p.stderr+p.stdout);assert p.returncode==0,p.stderr
shutil.copyfile(b/'fixture',o/'fixture.elf');env=dict(os.environ,GFX_DIAG='0');p=subprocess.run([str(b/'fixture'),str(o/'present-waits.jsonl')],env=env,capture_output=True,text=True,timeout=30);(o/'fixture.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
rows=[json.loads(s) for s in (o/'present-waits.jsonl').read_text().splitlines()];header,*frames,summary=rows
assert header['gfx_diag_required']==False and len(frames)==4
for i,f in enumerate(frames):
 assert f['frame']==i+1 and f['tickets'][0]['ticket']==i+1
 assert f['ticket_wait_ns']==sum(t['wait_ns'] for t in f['tickets'])
 assert f['present_ns']==f['ticket_wait_ns']+f['wait_gpu_idle_ns']+f['other_ns']
assert frames[1]['ticket_wait_ns']>=25_000_000 and frames[1]['wait_gpu_idle_ns']<10_000_000
assert frames[2]['wait_gpu_idle_ns']>=25_000_000 and frames[2]['ticket_wait_ns']<10_000_000
assert frames[3]['result']==-5 and frames[3]['stage']==2 and frames[3]['wait_gpu_idle_ns']==0
assert summary['frames']==4 and summary['dropped']==0 and summary['retained']==4
backend=(r/'renderer/base133/layers/01/backend.cpp').read_text();assert 'c.wait_pending(measurement);measurement.WaitGpu([&]{{LiftFrameWaitScope wait(LF_GPU);c.gpu->WaitGpuIdle();}});' in backend
assert inputs=={p:sha(r/p) for p in inputs}
result=dict(task='T3059',compiled_commit=c,inputs=inputs,command=cmd,binary_sha256=sha(o/'fixture.elf'),frames=frames,summary=summary,tests=['image blank failure duplicate old-generation gap and 10000 concurrent coherent snapshots','30ms ticket delay attributed only to ticket','30ms WaitGpuIdle delay attributed only to idle','failed ticket retains queue owners and does not invoke idle','per-frame totals reconcile','GFX_DIAG=0'],limits=['Wall duration, not GPU execution time.','Production queue and timing header with fake GPU waits; no native full Vulkan backend.','Only first 40000 frame records retained; totals and drop count survive overflow.','Rows flushed on orderly lift_vc_shutdown; abrupt crash loses unflushed rows.'])
(o/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS independent ticket/GPU delays, frame/ticket identities, failure/ownership and reconciled totals',flush=True)
