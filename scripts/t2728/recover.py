"""Resume established native closure with correct layer01 header precedence."""
from pathlib import Path
import subprocess,sys,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2728';O.mkdir(exist_ok=True)
if not (O/'build.json').exists():shutil.copy2(R/'out/t2708/build.json',O/'build.json')
s=subprocess.check_output(['git','-C',str(R),'show','5d612387:scripts/t2561/build.py'],text=True)
s=s.replace("B=Path('/tmp/me1-build/t2561');O=R/'out/t2561'", "B=Path('/tmp/me1-build/t2708');O=R/'out/t2728'")
s=s.replace("commit=git('rev-parse','HEAD').decode().strip()", "commit='5082522023725c724f4d724afa27830c0558408b'")
a=s.index('  if (layer==');b=s.index('\nshim=',a)
s=s[:a]+"  if layer=='01' or not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)\n"+s[b:]
# All layer01 headers precede the upstream/base includes in the actual F4 Switch recipe.
# Consumer, implementation and header remain the same Git revision; do not alter DetileImage arguments.
a=s.index('for job in jobs:\n');b=s.index("save();print(result['status']",a)
s=s[:a]+'''def build_one(job):
 previous=reusable.get(job['name'])
 if previous and previous.get('dependencies') and all(Path(d['path']).is_file() and sha(Path(d['path']))==d['sha256'] for d in previous['dependencies']) and previous['command']==job['command'] and sha(Path(job['source']))==previous['source_sha256'] and Path(previous['output']['path']).is_file() and sha(Path(previous['output']['path']))==previous['output']['sha256']:
  return previous
 cmd=job['command'];obj=Path(cmd[cmd.index('-o')+1]);obj.parent.mkdir(parents=True,exist_ok=True);before=sha(Path(job['source']));p=subprocess.run(cmd,cwd=U/'build',capture_output=True,text=True,timeout=300)
 (O/(job['name'].replace('/','_')+'.log')).write_text(p.stdout+p.stderr);job.update(rc=p.returncode,source_sha256=before,source_stable=before==sha(Path(job['source'])))
 if p.returncode==0:
  dest=O/'objects'/obj.relative_to(B);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(obj,dest)
  job['output']=dict(path=str(obj),sha256=sha(obj),persistent=str(dest))
  dep=Path(cmd[cmd.index('-MF')+1]);paths=dep.read_text().replace('\\\\\\n',' ').split(':',1)[1].split()
  job['dependencies']=[dict(path=n,sha256=sha(Path(n))) for n in dict.fromkeys(paths) if Path(n).is_file()]
 else:job['error']=p.stderr[-6000:]
 return job
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for job in pool.map(build_one,jobs):
  result['commands'].append(job);result['elapsed_seconds']=time.monotonic()-start;save();print(job['name'],job['rc'],flush=True)
result['status']='CLOSURE_COMPILED_NOT_LINKED' if all(j['rc']==0 for j in result['commands']) else 'BLOCKED_COMPILE'
''' +s[b:]
(O/'recovered-build.py').write_text(s);compile(s,str(O/'recovered-build.py'),'exec')
subprocess.run([sys.executable,str(O/'recovered-build.py')],check=True)
