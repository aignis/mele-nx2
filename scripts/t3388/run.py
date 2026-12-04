"""Re-run the unchanged historical capture with hardware data watchpoints."""
from pathlib import Path
import subprocess,os,json,hashlib,time,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3388';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3388/debugger');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
for p in (R/'out/t3384/limited/debugger').glob('*.deb'):subprocess.run(['dpkg-deb','-x',str(p),str(B/'root')],check=True)
d=json.loads((R/'out/t2765/result.json').read_text());assert sha(d['command'][0])==d['binary_sha256'];assert sha(d['command'][1])==d['capture_sha256']
shutil.copyfile(Path(__file__).with_name('watch.py'),O/'watch.py')
commands=['set pagination off','set confirm off','set auto-load off','set debuginfod enabled off','set disable-randomization off','unset environment LD_LIBRARY_PATH','handle SIGABRT stop print nopass','starti','source '+str(O/'watch.py'),'continue','info threads','thread apply all bt 24',"python emit('at_abort')",'quit'];(O/'watch.gdb').write_text('\n'.join(commands)+'\n');env=dict(os.environ,LD_LIBRARY_PATH=str(B/'root/usr/lib/x86_64-linux-gnu'),DEBUGINFOD_URLS='');env.update(d['environment_override']);started=time.time()
with (O/'watch.log').open('w')as log:p=subprocess.run([str(B/'root/usr/bin/gdb'),'-nx','-batch','-x',str(O/'watch.gdb'),'--args',*d['command']],cwd=d['cwd'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=900)
assert sha(d['command'][0])==d['binary_sha256'] and sha(d['command'][1])==d['capture_sha256'];(O/'run.json').write_text(json.dumps(dict(command=d['command'],cwd=d['cwd'],environment_override=d['environment_override'],binary_sha256=d['binary_sha256'],capture_sha256=d['capture_sha256'],rc=p.returncode,elapsed_s=time.time()-started,inferior_writes_by_debugger=False,breakpoints='hardware execute and hardware data write'),indent=2));print('DONE',p.returncode,time.time()-started,flush=True)
