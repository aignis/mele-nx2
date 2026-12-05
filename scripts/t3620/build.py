"""Build changed objects from one commit; selected control receipts supply command and include aliases only."""
import pathlib,subprocess,sys,json,importlib.util,hashlib,shutil,os
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True)
W=pathlib.Path('/tmp/me1-build/t3620');W.mkdir(parents=True,exist_ok=True)
gitfile=R/'.git'
if gitfile.is_file():
 gd=gitfile.read_text().split(': ',1)[1].strip().replace('\\','/')
 if len(gd)>2 and gd[1]==':':gd='/mnt/'+gd[0].lower()+gd[2:]
 os.environ['GIT_DIR']=gd;os.environ['GIT_WORK_TREE']=str(R)
B=O.parent;rev=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
spec=importlib.util.spec_from_file_location('receipt',R/'scripts/t1987/compile_with_receipt.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def blob(commit,path):return subprocess.check_output(['git','-C',str(R),'show',commit+':'+path])
def build(name,old,src,extra=[]):
 h=json.loads((B/old).read_text());maps={};inputs=[]
 for rec in h['headers']:
  if rec['origin']!='git':continue
  gp=rec['git_path'];orig=rec['local_path'];
  if gp=='runtime/switch/source/lift_runtime_trace.h':continue
  p=W/'inputs'/orig.lstrip('/');p.parent.mkdir(parents=True,exist_ok=True)
  commit=rev
  # Every source/header comes from the same declared task commit. Receipts supply command/alias paths only.
  if gp=='renderer/base133/base/video_core/amdgpu/liverpool.h':commit=rev
  p.write_bytes(blob(commit,gp));maps[orig]=str(p);inputs.append(m._record_git_file_before(str(R),commit,gp,str(p)))
 source=W/'source'/src;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(blob(rev,src));obj=W/(name+'.o');dep=W/(name+'.d');cmd=[];oldcmd=h['command'];i=0
 while i<len(oldcmd):
  x=oldcmd[i]
  if x in ['-o','-MF']:
   cmd.extend([x,str(obj if x=='-o' else dep)]);i+=2;continue
  if x==h['sources'][0]['local_path']:x=str(source)
  elif x in maps:x=maps[x]
  elif x.startswith('-I'):
   d=x[2:]
   if any(p.startswith(d.rstrip('/')+'/') for p in maps):x='-I'+str(W/'inputs'/d.lstrip('/'))
  elif x.startswith('-DR0V3_SOURCE_COMMIT='):pass # preserve selected hook identity macro
  cmd.append(x);i+=1
 if '-MF' not in cmd:cmd+=['-MMD','-MF',str(dep)]
 newinclude=W/'source/runtime/switch/source';newinclude.mkdir(parents=True,exist_ok=True);(newinclude/'lift_async_present.h').write_bytes(blob(rev,'runtime/switch/source/lift_async_present.h'))
 inputs.append(m._record_git_file_before(str(R),rev,'runtime/switch/source/lift_async_present.h',str(newinclude/'lift_async_present.h')))
 cmd[1:1]=['-I'+str(newinclude)]+extra
 rec,rc,out,err=m.compile_with_receipt(object_path=str(obj),receipt_path=str(O/(name+'.o.receipt.json')),command=cmd,source_repo=str(R),source_commit=rev,sources=[(src,str(source))],depfile=str(dep))
 (O/(name+'.log')).write_text(out+err)
 if rc:print(err[-6000:]);raise SystemExit(rc)
 # Compilation-generated headers all belong to the same current source commit.
 for x in inputs:m._finalize_file_after(x)
 rec['headers']=inputs
 rec['receipt_digest_sha256']=m.compute_receipt_digest(rec)
 (O/(name+'.o.receipt.json')).write_text(json.dumps(rec,indent=2))
 shutil.copyfile(obj,O/(name+'.o'));print(name,rec['object']['sha256'],flush=True)
 return rec
rows=[]
for name,old,src,extra in [
 ('lift_videoout','t2309-f3/lift_videoout.o.receipt.json','runtime/switch/source/lift_videoout.c',[]),
 ('lift_videocore_bridge','t2309-f3/lift_videocore_bridge.o.receipt.json','runtime/switch/source/lift_videocore_bridge.c',[]),
 ('lift_async_present_off','t2309-f3/lift_videoout.o.receipt.json','runtime/switch/source/lift_async_present.c',[]),
 ('lift_async_present_on','t2309-f3/lift_videoout.o.receipt.json','runtime/switch/source/lift_async_present.c',['-DLIFT_EXPERIMENT_ASYNC_PRESENT=1']),
 ('lift_render_job','t2309-f3/lift_render_job.o.receipt.json','runtime/switch/source/lift_render_job.c',[]),
 ('backend.cpp','t3602/objects/backend.cpp.o.receipt.json','renderer/base133/layers/01/backend.cpp',[])]:
 if len(sys.argv)>3 and name not in sys.argv[3:]:continue
 rows.append(build(name,old,src,extra))
(O/'objects.json').write_text(json.dumps(dict(commit=rev,objects=[x['object'] for x in rows],base='c5b73d3c/T3602 control: current coherent headers; CP untouched',guest_memory='UNPROTECTED: indirect/ASC/descriptors/resources/imported memory',limits='No NRO, ELF, graphics or performance validation'),indent=2))
