"""Run unchanged T2765 replay under a task-local debugger; no rebuild/patch."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil,time,resource,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3384';limited='--limited-core' in sys.argv
if limited:O=O/'limited'
O.mkdir(exist_ok=True);P=O/'debugger';P.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3384/debugger');B.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
packages=['gdb','libbabeltrace1','libipt2','libsource-highlight4t64','libdebuginfod1t64','libboost-regex1.83.0']
if not (B/'root/usr/bin/gdb').exists():
 p=subprocess.run(['apt-get','download',*packages],cwd=P,capture_output=True,text=True);(O/'debugger-download.log').write_text(p.stdout+p.stderr);assert p.returncode==0
 for f in P.glob('*.deb'):subprocess.run(['dpkg-deb','-x',str(f),str(B/'root')],check=True)
old=json.loads((R/'out/t2765/result.json').read_text());cmd=old['command'];assert sha(cmd[0])==old['binary_sha256'];assert sha(cmd[1])==old['capture_sha256']
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
before=O/'before';before.mkdir(exist_ok=True);saved=[]
for p in Path(old['cwd']).iterdir():
 if p.is_file():
  target=before/p.name
  if target.exists():assert sha(target)==sha(p)
  else:shutil.copy2(p,target)
  saved.append(dict(path=str(p),copy=str(target),sha256=sha(target)))
gdb=B/'root/usr/bin/gdb';env=dict(os.environ,LD_LIBRARY_PATH=str(B/'root/usr/lib/x86_64-linux-gnu'),DEBUGINFOD_URLS='');env.update(old['environment_override'])
extras=['frame 7','info registers rbx rsp rip','x/30gx $rbx','x/3gx $rbx+0xd0',"python open('/proc/%d/coredump_filter' % gdb.selected_inferior().pid,'w').write('0x14')",'set use-coredump-filter on'] if limited else []
gdbcommands=O/'capture.gdb';gdbcommands.write_text('\n'.join(['set pagination off','set confirm off','set debuginfod enabled off','set auto-load off','set disable-randomization off','unset environment LD_LIBRARY_PATH','handle SIGABRT stop print nopass','run','info program','info threads','thread apply all bt full 32','info registers','info sharedlibrary','info proc mappings']+extras+['generate-core-file '+str(O/'replay.core'),'quit'])+'\n')
resource.setrlimit(resource.RLIMIT_CORE,(-1,-1));started=time.time()
with (O/'gdb.log').open('w')as log:
 p=subprocess.run([str(gdb),'-nx','-batch','-x',str(gdbcommands),'--args',*cmd],cwd=old['cwd'],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=900)
d=dict(task='T3384',core_scope='file-backed private mappings and ELF headers; anonymous heap/stacks excluded after live stack/object capture' if limited else 'default',command=cmd,cwd=old['cwd'],environment_override=old['environment_override'],binary_sha256=sha(cmd[0]),capture_sha256=sha(cmd[1]),historical_binary_sha256=old['binary_sha256'],historical_capture_sha256=old['capture_sha256'],core_pattern=Path('/proc/sys/kernel/core_pattern').read_text().strip(),core_handler_exists=Path('/wsl-capture-crash').exists(),process_core_limit=resource.getrlimit(resource.RLIMIT_CORE),gdb_sha256=sha(gdb),debugger_packages=[dict(path=str(p),sha256=sha(p))for p in P.glob('*.deb')],gdb_rc=p.returncode,elapsed_s=time.time()-started,saved_before=saved,limits=['Debugger run; kernel core handler unchanged','No rebuild, binary patch, EOP or lifetime change','Does not establish F4 equivalence or resource version completeness'])
assert d['binary_sha256']==old['binary_sha256'] and d['capture_sha256']==old['capture_sha256'];d['core_exists']=(O/'replay.core').exists();(O/'capture.json').write_text(json.dumps(d,indent=2)+'\n');print('gdb rc',p.returncode,'core',d['core_exists'],'elapsed',d['elapsed_s'],flush=True)
