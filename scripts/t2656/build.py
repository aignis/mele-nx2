from pathlib import Path
import hashlib,io,json,shutil,subprocess,sys,tarfile
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2656';S=O/'source';S.mkdir(parents=True,exist_ok=True);(O/'objects').mkdir(exist_ok=True)
commit='a250464a6f748113f31505bf0f235fe370e2c641';G=['git','--git-dir='+str(R/'.git')]
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','runtime','scripts/t1987'])))as t:t.extractall(S,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=S/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(S/'renderer/base133/base'/gp,p)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
names=['lift_equeue.o','lift_overlay.o','lift_threads.o','lift_trace_capture.o','lift_trace_capture_switch.o','lift_render_job.o','lift_videocore_bridge.o','lift_videoout.o','t2624_trace.o','backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o'];rows=[];recipes=[]
for name in names:
 parent='t2538'if name.startswith('src__')else 't2595'if name in ['backend.cpp.o','lift_render_job.o','lift_videocore_bridge.o']else 't2608'if name=='lift_videoout.o'else 't2309-f3'
 template='lift_videoout.o'if name=='t2624_trace.o'else name
 if name=='t2624_trace.o':parent='t2608'
 prior=read(R/'out'/parent/(template+'.receipt.json'));gp=prior['sources'][0]['git_path'];root=str(Path(prior['sources'][0]['local_path']))[:-len(gp)].rstrip('/')
 cmd=[x.replace(root,str(S))for x in prior['command']]
 if name=='t2624_trace.o':
  gp='runtime/switch/source/t2624_trace.cpp';cmd[0]=cmd[0].removesuffix('gcc')+'g++';cmd=[x for x in cmd if not x.startswith('-DT2217_TRACE=')];cmd+=['-std=gnu++23']
 cmd[cmd.index('-c')+1]=str(S/gp);obj=O/'objects'/name;dep=O/'objects'/(name+'.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 cmd=[cmd[0],'-I'+str(S/'runtime/switch/source'),*cmd[1:],'-DLIFT_FLIP_DIAGNOSTIC=1','-DLIFT_RUNTIME_TRACE=0']
 # Preserve generated includes that otherwise survive only under /tmp.
 for i,x in enumerate(cmd):
  if x.startswith('-I/tmp/'):
   old=Path(x[2:]);old=Path(str(old).replace('/tmp/me1-build/t1958/final-src',str(R)));assert old.is_dir(),old
   if old.is_relative_to(R):
    cmd[i]='-I'+str(old);continue
   dest=O/'generated-includes'/hashlib.sha256(str(old).encode()).hexdigest()[:12]
   if not dest.exists():shutil.copytree(old,dest)
   cmd[i]='-I'+str(dest)
 recipes.append(dict(member=name,source=gp,command=cmd,template=str(R/'out'/parent/(template+'.receipt.json'))))
(O/'compile-plan.json').write_text(json.dumps(dict(commit=commit,units=recipes),indent=2)+'\n')
for u in recipes:
 name=u['member'];cmd=u['command'];src=S/u['source'];obj=O/'objects'/name;dep=O/'objects'/(name+'.d');rec=O/(name+'.receipt.json')
 if obj.exists()and rec.exists():
  rr=read(rec);assert sha(obj)==rr['object']['sha256']
 else:
  probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(O/'dependencies.txt');p=subprocess.run(probe,capture_output=True,cwd=O);assert p.returncode==0,(name,p.stderr.decode()[-2500:])
  deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p)for p in deps if Path(p).is_file()};headers=[(Path(p).relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),p)for p in before if Path(p).is_relative_to(S)and p!=str(src)]
  rr,rc,out,err=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rec),command=cmd,source_repo=str(R),source_commit=commit,sources=[(u['source'],str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(out+err);assert rc==0,(name,err[-2500:]);assert all(sha(p)==h for p,h in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in rr['sources']+rr['headers']);(O/(name+'.dependencies.json')).write_text(json.dumps(before,indent=2))
 rows.append(dict(member=name,path=str(obj),sha256=sha(obj),receipt=str(rec),receipt_sha256=sha(rec)));print('PASS',name,flush=True)
(O/'objects.json').write_text(json.dumps(dict(task='T2656',source_commit=commit,objects=rows),indent=2)+'\n')
