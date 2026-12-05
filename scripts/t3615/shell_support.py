"""Run five existing support transformations in private WSL scratch; no corpus generator."""
import json,subprocess,time,concurrent.futures,shutil,hashlib,os,tarfile,io
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3615';S=Path('/tmp/me1-build/t3615/source');B=S.parent/'shell';B.mkdir(parents=True,exist_ok=True);names={'bare_dispatch_guest.o','sw_libm_shims.o','sw_threads_asm.o','sw_gnm_driver.o','sw_heapwatch.o'};units=[u for u in json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text())['units'] if u['unit'] in names];start=time.monotonic();prior=json.loads((O/'shell-support.json').read_text()) if (O/'shell-support.json').exists() else None
if not (S/'runtime').exists():
 c=json.loads((O/'plan.json').read_text())['commit']
 with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'archive',c,'runtime','renderer','third_party']))) as archive:archive.extractall(S,filter='data')
if prior:
 units=[u for u in units if u['unit'] in {r['name'] for r in prior['results'] if r['status']!='PASS'}]
 c=json.loads((O/'plan.json').read_text())['commit'];gp='scripts/patch_pm4_driver.py';dst=S/gp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',c+':'+gp]))
def worker(u):
 name=u['unit'];cwd=B/name;cwd.mkdir(exist_ok=True);cmd=u['command'].replace('/tmp/me1-build/t1958/final-src',str(S));t=time.monotonic();env=dict(os.environ);env['PATH']='/opt/devkitpro/devkitA64/bin:'+env['PATH'];p=subprocess.run(['bash','-euo','pipefail','-c',cmd],cwd=cwd,env=env,capture_output=True,timeout=300);log=p.stdout+p.stderr;(O/(name+'.shell.log')).write_bytes(log);r=dict(name=name,status='PASS' if not p.returncode else 'COMPILE_FAILED',duration_s=time.monotonic()-t,command=cmd,error=log.decode(errors='replace')[-6000:] if p.returncode else '')
 if not p.returncode:dst=O/'objects'/name;shutil.copyfile(cwd/name,dst);r['object_sha256']=hashlib.sha256(dst.read_bytes()).hexdigest()
 return r
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(worker,units))
if prior:
 results=[r for r in prior['results'] if r['name'] not in {x['name'] for x in results}]+results
(O/('shell-support-corrected.json' if prior else 'shell-support.json')).write_text(json.dumps(dict(batch_wall_including_restage_s=time.monotonic()-start,results=results),indent=2)+'\n');print([(r['name'],r['status']) for r in results])
