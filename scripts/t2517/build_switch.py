"""Compile only the changed Switch backend from a frozen Git snapshot."""
import pathlib,subprocess,sys,json,shutil,hashlib,tarfile,io,time
G='/mnt/v/masseffect/me1-sw2/.git';O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2517');O.mkdir(exist_ok=True);W=pathlib.Path('/tmp/me1-build/t2517-switch');R=W/'source';R.mkdir(parents=True,exist_ok=True)
commit=sys.argv[1]
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
paths=['renderer/base133','runtime/switch/source','runtime/bare','scripts/t1987/compile_with_receipt.py','scripts/t2512','scripts/t2517','scripts/t2004/worker_bank.py']
data=subprocess.check_output(['git','--git-dir='+G,'archive',commit,*paths])
with tarfile.open(fileobj=io.BytesIO(data)) as archive:archive.extractall(R,filter='data')
overlay=R/'header-overlay/video_core/amdgpu/liverpool.h';overlay.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'renderer/base133/base/video_core/amdgpu/liverpool.h',overlay)
recipe=json.loads(subprocess.check_output(['git','--git-dir='+G,'show',commit+':metadata/tasks/T2181/recipe.json']))
u=next(u for u in recipe['units'] if u['unit']=='backend.cpp.o')
cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2181-f2/source',str(R)) for x in u['command']]
obj=W/'backend.cpp.o';dep=W/'backend.cpp.o.d';cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
# No historical layer additions or unrelated compile-unit changes.
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(W/'dependencies.txt')
run=subprocess.run(probe,cwd=W,capture_output=True,text=True);(O/'switch-dependencies.log').write_text(run.stdout+run.stderr);assert run.returncode==0,run.stderr[-3500:]
deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if pathlib.Path(p).is_file()}
headers=[]
for p in before:
 path=pathlib.Path(p)
 if path.is_relative_to(R) and p!=cmd[cmd.index('-c')+1]:
  gp=path.relative_to(R).as_posix().replace('header-overlay/','renderer/base133/base/');headers.append((gp,p))
  if gp.startswith('renderer/'):
   assert pathlib.Path(p).read_bytes()==subprocess.check_output(['git','--git-dir='+G,'show','50623881:'+gp]),gp
sys.path.insert(0,str(R/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
start=time.time();rec,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name='backend.cpp.o',receipt_path=str(O/'backend.cpp.o.receipt.json'),command=cmd,source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,sources=[('renderer/base133/layers/01/backend.cpp',cmd[cmd.index('-c')+1])],headers=headers,depfile=str(dep),depfile_repo_root=str(R))
(O/'switch-compile.log').write_text(stdout+stderr);assert rc==0,stderr[-3500:]
assert all(sha(p)==v for p,v in before.items())
assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in rec['sources']+rec['headers'])
shutil.copyfile(obj,O/'backend.cpp.o')
(O/'switch-object.json').write_text(json.dumps(dict(status='PASS_TARGETED_OBJECT',commit=commit,seconds=time.time()-start,command=cmd,sha256=sha(obj),bytes=obj.stat().st_size,receipt_sha256=sha(O/'backend.cpp.o.receipt.json'),source_sha256=sha(R/'renderer/base133/layers/01/backend.cpp'),limits=['Targeted backend object only; not linked, no THOR-2 or console measurement','Inherited external include trees recorded in compiler receipt']),indent=2))
print('PASS backend.cpp.o',sha(obj),obj.stat().st_size,flush=True)
