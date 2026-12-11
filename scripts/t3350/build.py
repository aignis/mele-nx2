"""Rebuild only final dependency-gate consumers, using their selected compile recipes."""
import io,tarfile,json,subprocess,hashlib,sys,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3350';B=Path('/tmp/me1-build/t3350');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','e2/t3350-closure'],text=True).strip();gate=load(O/'dependency-gate.json')
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'renderer/base133','renderer/switch_videocore','runtime/switch','runtime/bare','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
rows=load(O/'objects.json')['objects']if (O/'objects.json').exists()else []
for unit in gate['rebuild']:
 name=unit['member'];rec=load(unit['receipt']);sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'];src=S/gp;obj=B/name;dep=B/(name+'.d');cmd=[x.replace(oldroot,str(S))for x in rec['command']];cmd=[x for x in cmd if not x.startswith('-fdump-')]
 for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,(name,p.stderr[-3000:])
 headers=[]
 for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
  q=Path(p).resolve()
  if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
 rp=O/(name+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,(name,stderr[-3000:]);assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']+receipt['headers']);target=O/name;shutil.copyfile(obj,target);rows=[r for r in rows if r['member']!=name]+[dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=c)];(O/'objects.json').write_text(json.dumps(dict(commit=c,objects=rows),indent=2));print('PASS rebuilt',name,sha(target),flush=True)
