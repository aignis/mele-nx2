"""Native Linux bank; fake time/readiness, real input core + Switch adapter + overlay marker/log path."""
import hashlib,json,subprocess,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2712');O.mkdir(exist_ok=True)
def run(cmd,**kw):
 r=subprocess.run(cmd,text=True,capture_output=True,**kw)
 if r.returncode:
  (O/'failure.log').write_text(r.stdout+r.stderr);raise RuntimeError(r.stdout+r.stderr)
 return r.stdout
execution=uuid.uuid4().hex[:12]
src=R/'runtime/switch/source';fixture=R/'tests/t2712';results=[]
for name,flags in [('ready',[]),('no-ready',['-DNO_READY'])]:
 exe=O/name
 cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-ffunction-sections','-fdata-sections','-I'+str(src),'-I'+str(fixture),*flags,str(fixture/'fixture.c'),str(src/'lift_autobench.c'),str(src/'lift_autobench_switch.c'),str(src/'lift_overlay.c'),'-Wl,--gc-sections','-o',str(exe)]
 run(cmd)
 for scenario in (['core','disabled','success','abort'] if name=='ready' else ['timeout']):
  case=O/(execution+'-'+name+'-'+scenario);case.mkdir(exist_ok=True)
  cfg=case/'sdmc:/me1/autobench.cfg';cfg.parent.mkdir(parents=True,exist_ok=True)
  if scenario not in ('core','disabled'):cfg.write_text('enabled=1\ntimeout_ms=3000\nsettle_ms=1000\npress=100,100,1\n')
  stdout=run([str(exe),scenario],cwd=case);(case/'stdout.log').write_text(stdout)
  rec=case/'autobench.jsonl';events=[json.loads(l) for l in rec.read_text().splitlines()] if rec.exists() else []
  if scenario in ('success','abort','timeout'):
   expected={'success':'DONE','abort':'ABORT','timeout':'LOAD_TIMEOUT'}[scenario];assert events[-1]['event']==expected
   if scenario=='success':assert events[-1]['now_ms']-events[-1]['mark_ms']==100000
  results.append(dict(name=name,scenario=scenario,stdout=stdout,receipt=str(rec) if rec.exists() else None,events=events))
receipt=dict(task='T2712',status='HOST_BANK_PASS',results=results,sources={str(p.relative_to(R)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [src/'lift_autobench.c',src/'lift_autobench_switch.c',src/'lift_autobench.h',fixture/'fixture.c']},limits=['Readiness fixture is synthetic; no demonstrated game load-ready predicate or calibrated save-menu press sequence is delivered. Missing weak readiness hook fails closed by timeout.','Single run bank; libnx exposes next-load API, actual loader capability not tested; no automatic chaining.','No production compile/link/NRO/FTP. Physical correctness pending morning batch and E2 composition/gates.'])
(O/'bank-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS',[(r['name'],r['scenario']) for r in results])
