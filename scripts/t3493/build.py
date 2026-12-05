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
rec=json.loads((R/'out/t3179/backend.cpp.o.receipt.json').read_text());sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');gp=sr['git_path'];src=S/gp;obj=B/'backend.cpp.o';dep=B/'backend.cpp.o.d'
cmd=[x.replace(oldroot,str(S)) for x in rec['command']];cmd.insert(1,'-DT3367_BLACKBOX_GUARD=1')
for flag,value in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=value
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
headers=[]
for p in dep.read_text().replace('\\\n',' ').split(':',1)[1].split():
 q=Path(p).resolve()
 if q.is_file()and q.is_relative_to(S)and q!=src:headers.append((q.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),str(q)))
rp=O/'backend.cpp.o.receipt.json';receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name='backend.cpp.o',receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers']);target=O/obj.name;shutil.copyfile(obj,target)
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def symbols(path):return subprocess.check_output([nm,'-g','--defined-only',str(path)],text=True)
a=symbols(R/'out/t3179/backend.cpp.o');b=symbols(target);(O/'symbols.txt').write_text(b)
exports=['lift_capture_present_trace_adopt','lift_vc_present_mark','lift_vc_present_close','lift_vc_present_boundary','lift_vc_present_snapshot']
for x in exports:assert ' T '+x+'\n' in b
api=lambda s:{l.split()[-1] for l in s.splitlines() if ' T lift_' in l}
assert api(a)<=api(b),api(a)-api(b)
assert src.read_bytes()==subprocess.check_output(G+['show','a4bee97e:'+gp])
for h in headers:
 if h[0].endswith(('blackbox116.h','commands116.h')):continue
 assert Path(h[1]).read_bytes()==subprocess.check_output(G+['show','a4bee97e:'+h[0]]),h[0]
src_text=src.read_text();assert 'state.Presented(' in src_text and 'T2736::Emit(RV_FRAME)' in src_text
row=dict(task='T3493',status='PASS_SWITCH_BACKEND_CONTRACTS',commit=C,member='backend.cpp.o',enabled=1,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=C,source_sha256=sha(src),exports=exports,control_exports_preserved=sorted(api(a)),control_backend_identical=True,non_guard_headers_identical_to_control=True,hud_presented_preserved=True,consumers='use delivery.json: backend plus four rebuilt shared-contract consumers; retain other enabled=1 T3376 members',limits=['Object delivery only; no NRO, QEMU graphics or physical PASS','Source branch restores control header versions for reproducible backend build; integrate artifact selection rather than roll back integration headers'])
(O/'objects.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row,indent=2))
