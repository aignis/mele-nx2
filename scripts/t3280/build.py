"""Rebuild all extended Snapshots consumers plus final sampler/HUD sources."""
import io,tarfile,json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3280';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3280');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/e2/t3280-joint-nro'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer/base133','renderer/switch_videocore','runtime/switch','runtime/bare','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
selection=json.loads((R/'out/t3264/link-selection.json').read_text());graphic=json.loads((R/'out/t3216/graphic-selection.json').read_text())['objects'];runtime={r['member']:r for r in selection['objects']};templates={r['member']:r for r in graphic};templates.update(runtime)
units=['backend.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o','t8_diag_switches.cpp.o','lift_session.o','lift_overlay.o','lift_profile_integration.o'];rows=[]
for name in units:
 cached=O/(name+'.receipt.json');target=O/name
 if cached.exists() and target.exists():
  old=json.loads(cached.read_text())
  if old['compile_returncode']==0 and sha(target)==old['object']['sha256'] and all(hashlib.sha256(subprocess.check_output(G+['show',c+':'+x['git_path']])).hexdigest()==x['sha256_after'] for x in old['sources']+old['headers']):
   rows.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(cached),receipt_sha256=sha(cached),source_commit=old['sources'][0]['commit']));print('PASS cached exact inputs',name,flush=True);continue
 row=templates['lift_session.o'  if name=='lift_profile_integration.o' else name];rec=json.loads(Path(row['receipt']).read_text());sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'] if name!='lift_profile_integration.o' else 'runtime/switch/source/lift_profile_integration.c';src=S/gp;obj=B/name;dep=B/(name+'.d');cmd=[x.replace(oldroot,str(S))for x in rec['command']]
 cmd=[x for x in cmd if not x.startswith('-fdump-')]
 for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 headers=[]
 for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
  q=Path(p).resolve()
  if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
 rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']);target=O/name;shutil.copyfile(obj,target);rows.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=c));print('PASS',name,sha(target),flush=True)
archive=O/'libvideocore-t3280.a';shutil.copyfile(selection['archive']['archive'],archive);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'rcs',str(archive),*[r['path']for r in rows[:3]]],check=True)
(O/'handoff.json').write_text(json.dumps(dict(commit=c,objects=rows,archive=dict(archive=str(archive),archive_sha256=sha(archive),backend=rows[0],status='PENDING_LAYOUT_GATE')),indent=2)+'\n')
