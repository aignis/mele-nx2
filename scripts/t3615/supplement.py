"""Resolve preparation paths against pinned Git tree and compile only omitted units."""
import json,subprocess,time,hashlib,concurrent.futures,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3615';S=Path('/tmp/me1-build/t3615/source');G=['git','--git-dir='+str(R/'.git')];plan=json.loads((O/'plan.json').read_text());c=plan['commit'];t=time.monotonic();files=subprocess.check_output(G+['ls-tree','-r','--name-only',c],text=True).splitlines();repairs=[]
# Export only missing tracked support; never generate corpus or import files.
for u in plan['units']:
 if u['source_exists']:continue
 src=Path(u['source']);gp=src.relative_to(S).as_posix() if src.is_relative_to(S) else None
 matches=[gp] if gp in files else [p for p in files if Path(p).name==src.name and p.startswith(('runtime/','scripts/'))]
 if len(matches)!=1:continue
 gp=matches[0];dst=S/gp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(subprocess.check_output(G+['show',c+':'+gp]));cmd=u['command'].copy();cmd[cmd.index('-c')+1]=str(dst);u.update(command=cmd,source=str(dst),source_sha256=hashlib.sha256(dst.read_bytes()).hexdigest());repairs.append(u)
# Headers from frozen command templates must also come from the same commit.
for gp in files:
 if gp.startswith(('scripts/t3556/frozen/','scripts/t3557/frozen/')):
  dst=S/gp;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(subprocess.check_output(G+['show',c+':'+gp]))
prep=time.monotonic()-t;begin=time.monotonic()
def worker(u):
 st=time.monotonic();p=subprocess.run(u['command'],cwd=S,capture_output=True,timeout=300);log=p.stdout+p.stderr;(O/(u['name']+'.supplement.log')).write_bytes(log);r=dict(name=u['name'],source=u['source'],source_sha256=u['source_sha256'],command=u['command'],status='PASS' if p.returncode==0 else 'COMPILE_FAILED',duration_s=time.monotonic()-st,error=log.decode(errors='replace')[-6000:] if p.returncode else '')
 if not p.returncode:dst=O/'objects'/u['name'];dst.parent.mkdir(exist_ok=True);shutil.copyfile(u['object'],dst);r['object_sha256']=hashlib.sha256(dst.read_bytes()).hexdigest()
 return r
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(worker,repairs))
(O/'supplement.json').write_text(json.dumps(dict(preparation_s=prep,compilation_wall_s=time.monotonic()-begin,results=results),indent=2)+'\n');print([(r['name'],r['status']) for r in results])
