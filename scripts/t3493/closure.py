"""Build the complete T3179 backend with only the T3367 header guards enabled."""
import io,tarfile,json,subprocess,hashlib,sys,shutil
from pathlib import Path
W=Path(__file__).resolve().parents[2]; R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3493';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3493');S=B/'source';S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','refs/heads/entrega/3493-blackbox-backend'],text=True).strip(); sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'renderer','runtime','scripts/t1987'])))as t:t.extractall(S,filter='data')
for p in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 d=S/'header-overlay'/p;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/p,d)
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
def build(row):
 rec=json.loads(Path(row['receipt']).read_text());sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'];src=S/gp;obj=B/row['member'];dep=B/(row['member']+'.d')
 cmd=[x.replace(oldroot,str(S)) for x in rec['command']];cmd.insert(1,'-DT3367_BLACKBOX_GUARD=1')
 for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/(row['member']+'.probe.txt'));p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 headers=[]
 for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
  q=Path(p).resolve()
  if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
 rp=O/(row['member']+'.receipt.json');receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=row['member'],receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(row['member']+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers']);target=O/obj.name;shutil.copyfile(obj,target)
 
  return dict(row,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=C,reused=False)

from concurrent.futures import ThreadPoolExecutor
rows=json.loads((R/'out/t3376/objects.json').read_text())['objects']
wanted={'src__video_core__buffer_cache__buffer_cache.cpp.o','src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','src__video_core__renderer_vulkan__vk_shader_hle.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o'}
with ThreadPoolExecutor(max_workers=4) as pool: rebuilt=list(pool.map(build,[r for r in rows if r['enabled']==1 and r['member'] in wanted]))
(O/'closure.json').write_text(json.dumps(rebuilt,indent=2)+'\n');print('PASS coherent consumers',len(rebuilt))
