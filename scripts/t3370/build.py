"""Compile only isolated presentation variant from accepted F4 renderer recipes."""
import io,tarfile,json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3370';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3370');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3370-va-lock-audit'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer','runtime','scripts/t1987','scripts/t2004'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
unit=next(x for x in json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text())['units']if x['unit']=='src__video_core__buffer_cache__buffer.cpp.o');rec=dict(command=unit['command'],sources=[dict(git_path='renderer/base133/layers/00/buffer.cpp',local_path=unit['command'][unit['command'].index('-c')+1])]);sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'];src=S/gp;rows=[]
for enabled in [0,1]:
 name='buffer-normal-va-'+str(enabled)+'.cpp.o';obj=B/name;dep=B/(name+'.d');cmd=[x.replace(oldroot,str(S))for x in rec['command']];cmd=[x for x in cmd if not x.startswith('-fdump-')];cmd.insert(1,'-DT3370_SKIP_NORMAL_VA_DIAG='+str(enabled))
 for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 headers=[]
 for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
  q=Path(p).resolve()
  if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
 rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name='src__video_core__buffer_cache__buffer.cpp.o',receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']);target=O/name;shutil.copyfile(obj,target);rows.append(dict(member='src__video_core__buffer_cache__buffer.cpp.o',enabled=enabled,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=c));print('PASS',name,sha(target),flush=True)
(O/'objects.json').write_text(json.dumps(dict(commit=c,base='506238816c9fae32768354fa0b1a5591f562cff0',objects=rows,status='OBJECTS_ONLY_R0_PENDING',mix_with_joint_capture=False),indent=2)+'\n')
