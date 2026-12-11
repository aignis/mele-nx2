import subprocess,time,json
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3349';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3349-test');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','e1/t3349-scene-result'],text=True).strip()
paths=['runtime/switch/source/'+n for n in ['lift_capture_context.c','lift_capture_context.h','lift_scene_observe.c','lift_scene_calibration_abi.h','lift_scene_result.h','lift_capture_exit.h','lift_session.h','lift_off_bench.h']]+['scripts/t3349/bank.c']
for p in paths:
 q=B/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(subprocess.check_output(G+['show',c+':'+p]))
cmd=['aarch64-linux-gnu-gcc','-D_GNU_SOURCE','-std=c11','-O1','-Wl,--wrap=fopen','-I'+str(B/'runtime/switch/source'),*[str(B/p)for p in paths if p.endswith('.c')],'-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
cases=[]
for case in ['valid','budget','invalid','absent','signal','identity','path','io']:
 d=O/(case+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],cwd=d,capture_output=True,text=True,timeout=10);(d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 if (d/'scene-mark.json').exists():
  r=json.loads((d/'scene-mark.json').read_text());assert r['scene_ready']is None and r['scene_ready_reason']=='no_accredited_scene_readiness_signal';assert r['observation']['scene_ready']is None
 cases.append(dict(case=case,path=str(d),log=p.stdout));print('PASS',case)
(O/'tests.json').write_text(json.dumps(dict(status='PASS',commit=c,cases=cases,scope='Real observer receipt and mark coordinator; controlled calibration outcomes and OS filesystem destinations. No physical readiness accreditation.'),indent=2))
