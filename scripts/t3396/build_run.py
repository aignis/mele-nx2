"""Isolated coherent native Sirit closure; existing recipes, no production changes."""
from pathlib import Path
import subprocess,os,json,hashlib,shutil,time,tarfile,io,shlex,sys,concurrent.futures,functools
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3396';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3396');S=B/'source';T=B/'unified/src';U=Path('/home/icasula/e3-t5-f952-20261123');UP=U/'upstream';SP=UP/'externals/sirit';N=B/'sirit';BASE='506238816c9fae32768354fa0b1a5591f562cff0';start=time.time();origin={}
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def git(repo,*args):return subprocess.check_output(['git','-C',str(repo),*args])
def freeze(repo,commit,dest,paths):
 dest.mkdir(parents=True,exist_ok=True)
 with tarfile.open(fileobj=io.BytesIO(git(repo,'archive',commit,*paths)))as a:a.extractall(dest,filter='data')
 for p in dest.rglob('*'):
  if p.is_file():origin[str(p.resolve())]=(str(repo),commit,p.relative_to(dest).as_posix())
def cp(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst);origin[str(dst.resolve())]=origin[str(src.resolve())]
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
uc=git(UP,'rev-parse','HEAD').decode().strip();sc=git(SP,'rev-parse','HEAD').decode().strip();freeze(R,BASE,S,['renderer','runtime','scripts/t1987']);freeze(UP,uc,B/'upstream',['src']);freeze(SP,sc,N,['src','include']);spirv=SP/'externals/SPIRV-Headers';spirvc=git(spirv,'rev-parse','HEAD').decode().strip();freeze(spirv,spirvc,N/'externals/SPIRV-Headers',['include'])
for srcroot in [B/'upstream/src',S/'renderer/base133/base']:
 for p in srcroot.rglob('*'):
  if p.is_file():cp(p,T/p.relative_to(srcroot))
for gp in ['core/memory.h','core/debug_state.h','core/emulator_settings.h']:cp(B/'upstream/src'/gp,T/gp)
for layer in ['01','10']:
 for p in (S/f'renderer/base133/layers/{layer}').rglob('*.h'):
  dest=T/p.relative_to(S/f'renderer/base133/layers/{layer}')
  if layer=='01' or not dest.exists():cp(p,dest)
assert 'std::set<std::string> extensions' in (T/'sirit/sirit.h').read_text()

VK=UP/'externals/vulkan-headers';vc=git(VK,'rev-parse','HEAD').decode().strip();freeze(VK,vc,B/'vulkan',['include'])
old=json.loads((R/'out/t2728/build.json').read_text());link=json.loads((R/'out/t3392/link.json').read_text());selected=set(link['command']);jobs=[]
# Preserve the existing T2106 method needed by auxiliary backend. It is not a Git blob.
method_recipe=(R/'out/t2728/recovered-build.py').read_text();fragment=method_recipe[method_recipe.index("s=(T/'core/memory.h')"):method_recipe.index("for layer in ['01','10']:")];exec(fragment);origin.pop(str((T/'core/memory.h').resolve()))
shim=B/'linux_commands.h';shim.write_text('#pragma once\n#include "video_core/renderer_vulkan/vk_common.h"\n#include "commands116.h"\nstatic_assert(sizeof(Blackbox116::Command)==sizeof(vk::CommandBuffer));\n')
# Find exact frozen auxiliary sources in base tree, never credit transformed bytes as blobs.
basepaths=git(R,'ls-tree','-r','--name-only',BASE).decode().splitlines();blobpaths={}
for line in git(R,'ls-tree','-r',BASE).decode().splitlines():
 meta,gp=line.split('\t',1);blobpaths.setdefault(meta.split()[2],gp)
coherent=json.loads((R/'out/t3392/objects.json').read_text());replaced={x['old_object']:x['path'] for x in coherent['objects'] if x['group']=='consumer'}
for row in old['commands']:
 oldobj=replaced.get(row['output']['persistent'],row['output']['persistent'])
 if oldobj not in selected or not any(y['path'].endswith('/vulkan.hpp')for y in row['dependencies']):continue
 gp=row['name']
 if gp.startswith('aux/'):
  source=Path(row['source_origin']);data=source.read_bytes();blob=git(R,'hash-object','--stdin') if False else subprocess.check_output(['git','-C',str(R),'hash-object','--stdin'],input=data).decode().strip();assert blob in blobpaths,(gp,blob);path=blobpaths[blob];dest=B/'aux/sources'/source.name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(data);origin[str(dest.resolve())]=(str(R),BASE,path)
 else:
  candidates=[S/'renderer/base133/layers/01'/Path(gp).name,S/'renderer/base133/base'/gp,B/'upstream/src'/gp]
  if gp in ['video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_master_semaphore.cpp']:candidates.insert(0,S/'renderer/base133/layers/10'/Path(gp).name)
  source=next(p for p in candidates if p.exists());dest=T/gp;cp(source,dest)
 cmd=[x.replace('/tmp/me1-build/t2708',str(B)).replace(str(VK),str(B/'vulkan'))for x in row['command']if x!='-DNDEBUG'];jobs.append(dict(name=gp,command=cmd,source=str(dest),old_object=oldobj,group='vulkan-consumer'))
# The six native dependencies are selected link members, not a full native rebuild.
cc=json.loads((U/'build/compile_commands.json').read_text());blocks=(O/'native-vulkan-deps.txt').read_text().split('\n\n')
for block in blocks:
 if '/vulkan.hpp'not in block:continue
 oldobj=block.splitlines()[0].split(': #deps')[0];assert oldobj in selected;gp=oldobj.split('CMakeFiles/shadps4.dir/src/')[1][:-2];row=next(x for x in cc if x['file']==str(UP/'src'/gp));cmd=[x.replace(str(VK),str(B/'vulkan')) for x in shlex.split(row['command'])if x!='-DNDEBUG'];cmd[1:1]=['-I'+str(T)];cmd.extend(['-MD','-MF',str(B/(Path(gp).name+'.d'))]);jobs.append(dict(name=gp,command=cmd,source=str(B/'upstream/src'/gp),old_object=oldobj,group='vulkan-native'))
assert len(jobs)==64,len(jobs)
sys.path.insert(0,str(S/'scripts/t1987'));import compile_with_receipt as wrapper
wrapper._git_blob_info=functools.lru_cache(maxsize=None)(wrapper._git_blob_info);rows=[]
def build(job):
 name=job['name'].replace('/','__');obj=B/'objects'/(name+'.o');obj.parent.mkdir(exist_ok=True);dep=obj.with_suffix('.d');cmd=job['command'].copy();src=Path(job['source'])
 for flag,val in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=val
 layout=job['name'].endswith('vk_common.cpp') or job['name']=='aux/readback'
 if layout:cmd.extend(['-Xclang','-fdump-record-layouts'])
 rp=O/(name+'.receipt.json');dest=O/(name+'.o')
 if rp.exists() and dest.exists():
  prior=json.loads(rp.read_text());assert prior['command']==cmd and sha(dest)==prior['object']['sha256'];assert all(sha(x['local_path'])==x['sha256_after']==x['sha256_before']==x['git_blob_sha256'] for x in prior['sources']+prior['headers']);assert all(sha(x['path'])==x['sha256']for x in prior['uncredited_dependencies']);print('KEEP',job['name'],flush=True);return dict(name=job['name'],group=job['group'],path=str(dest),sha256=sha(dest),receipt=str(rp),receipt_sha256=sha(rp),old_object=job.get('old_object'),command=cmd)

 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(obj.with_suffix('.probe'));p=subprocess.run(probe,cwd=U/'build',capture_output=True,text=True);assert p.returncode==0,(job['name'],p.stderr[-3000:])
 paths=[Path(x).resolve() for x in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()if Path(x).is_file()];before={str(p):sha(p)for p in paths};headers=[];uncredited=[]
 for p in paths:
  if p==src:continue
  ident=origin.get(str(p))
  if ident:
   repo,commit,gp=ident;rec=wrapper._record_git_file_before(repo,commit,gp,str(p));assert rec['git_blob_sha256']==rec['sha256_before'];headers.append(rec)
  else:uncredited.append(dict(path=str(p),sha256=before[str(p)],scope='dependency retained by hash; no Git blob accreditation'))
 repo,commit,gp=origin[str(src.resolve())];rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=str(obj),object_name=name+'.o',receipt_path=str(rp),command=cmd,source_repo=repo,source_commit=commit,sources=[(gp,str(src))],headers=[],depfile=str(dep),depfile_repo_root='/__t3392_no_implicit_single_repo_headers__')
 (O/(name+'.log')).write_text(stdout+stderr);assert rc==0,(job['name'],stderr[-4000:])
 for rec in headers:wrapper._finalize_file_after(rec);assert rec['sha256_after']==rec['sha256_before']==rec['git_blob_sha256']
 assert all(sha(p)==s for p,s in before.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']);receipt['headers']=headers;receipt['uncredited_dependencies']=uncredited;receipt['producer_extension']='scripts/t3392/build_run.py multi-repository header capture before/after actual compile';receipt['receipt_digest_sha256']=wrapper.compute_receipt_digest(receipt);rp.write_text(json.dumps(receipt,indent=2)+'\n');dest=O/(name+'.o');shutil.copyfile(obj,dest);row=dict(name=job['name'],group=job['group'],path=str(dest),sha256=sha(dest),receipt=str(rp),receipt_sha256=sha(rp),old_object=job.get('old_object'),command=cmd);print('PASS',job['name'],flush=True);return row

with concurrent.futures.ThreadPoolExecutor(max_workers=3)as pool:
 for row in pool.map(build,jobs):
  rows.append(row);(O/'objects.json').write_text(json.dumps(dict(base=BASE,upstream=uc,vulkan=vc,objects=rows),indent=2))
cmd=link['command'].copy()
for row in rows:assert cmd.count(row['old_object'])==1;cmd[cmd.index(row['old_object'])]=row['path']
binary=O/'replay-coherent';cmd[cmd.index('-o')+1]=str(binary);cmd=[x.replace('/out/t3392/replay-coherent.map','/out/t3396/replay-coherent.map')for x in cmd];inputs=[]
for arg in cmd:
 p=Path(arg)if arg.startswith('/')else U/'build'/arg
 if p.is_file()and p.suffix in ['.o','.a','.so']:inputs.append(dict(path=str(p),sha256=sha(p),scope='T3396 Vulkan debug closure'if str(p).startswith(str(O))else 'inherited retained by hash; source-to-object not accredited'))
p=subprocess.run(cmd,cwd=U/'build',capture_output=True,text=True,timeout=300);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-4000:];assert all(sha(x['path'])==x['sha256']for x in inputs);(O/'link.json').write_text(json.dumps(dict(command=cmd,inputs=inputs,binary_sha256=sha(binary),rc=p.returncode),indent=2))
hist=json.loads((R/'out/t2765/result.json').read_text());assert sha(hist['command'][0])==hist['binary_sha256'];assert sha(hist['command'][1])==hist['capture_sha256'];run=[str(binary),*hist['command'][1:]];env=dict(os.environ);env.update(hist['environment_override']);print('RUN',flush=True);t=time.time()
with (O/'replay.stdout').open('w')as stdout,(O/'replay.stderr').open('w')as stderr:
 try:p=subprocess.run(run,cwd=hist['cwd'],env=env,stdout=stdout,stderr=stderr,timeout=180);rc=p.returncode;timeout=False
 except subprocess.TimeoutExpired:rc=None;timeout=True
(O/'run.json').write_text(json.dumps(dict(command=run,cwd=hist['cwd'],environment_override=hist['environment_override'],rc=rc,timeout=timeout,elapsed_s=time.time()-t,binary_sha256=sha(binary),historical_binary_sha256=sha(hist['command'][0]),capture_sha256=sha(hist['command'][1]),total_elapsed_s=time.time()-start,status='RUN_OBSERVED_NOT_R0_PASS'),indent=2));print('DONE',rc,flush=True)
