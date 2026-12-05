"""Build one experimental F4 backend object; no new headers, Blackbox, NRO or graphics gate."""
from pathlib import Path
import subprocess,hashlib,tarfile,io,json,sys,shutil,functools,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3537';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3537');S=B/'source';S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];BASE='a4bee97efd698fe5cb98cd54da61a262ca40d6dd';C='d38ba546afb7abd8b84d99fa75f1764d71d250fd';GP='renderer/base133/layers/01/backend.cpp'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',BASE,'renderer','runtime','scripts/t1987'])))as t:t.extractall(S,filter='data')
source=subprocess.check_output(G+['show',C+':'+GP]);(S/GP).write_bytes(source)
old=subprocess.check_output(G+['show',BASE+':'+GP]);before=b'c.wait_pending(measurement);measurement.WaitGpu([&]{c.gpu->WaitGpuIdle();});measurement.stage=4;';after=b'c.wait_pending(measurement);/* T3537/#882 experimental: global present CP drain omitted; ASC risk accepted. */measurement.stage=4;';assert old.count(before)==1 and old.replace(before,after)==source
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=S/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(S/'renderer/base133/base'/gp,p)
sys.path.insert(0,str(S/'scripts/t1987'));import compile_with_receipt as wrapper
wrapper._git_blob_info=functools.lru_cache(maxsize=None)(wrapper._git_blob_info)
rec=json.loads((R/'out/t3179/backend.cpp.o.receipt.json').read_text());sr=rec['sources'][0];oldroot=sr['local_path'][:-len(sr['git_path'])].rstrip('/');src=S/GP;obj=B/'backend.cpp.o';dep=B/'backend.cpp.d';cmd=[x.replace(oldroot,str(S)) for x in rec['command']]
# Preserve control compile flags, including diagnostic identity macro; recipe binds actual source commit separately.
for flag,val in [('-c',str(src)),('-o',str(obj)),('-MF',str(dep))]:cmd[cmd.index(flag)+1]=val
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);(O/'probe.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
paths=[Path(x).resolve() for x in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()if Path(x).is_file()];headers=[];uncredited=[];hashes={str(p):sha(p)for p in paths}
for p in paths:
 if p==src.resolve():continue
 if p.is_relative_to(S):
  gp=p.relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/');h=wrapper._record_git_file_before(str(R),BASE,gp,str(p));assert h['git_blob_sha256']==h['sha256_before'];headers.append(h)
 else:uncredited.append(dict(path=str(p),sha256=sha(p),scope='external/toolchain retained by hash; not Git-accredited'))
rp=O/'backend.cpp.o.receipt.json';receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=str(obj),object_name=obj.name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=C,sources=[(GP,str(src))],headers=[],depfile=str(dep),depfile_repo_root='/__t3537_explicit_baseline_headers__');(O/'compile.log').write_text(stdout+stderr);assert rc==0,stderr[-3000:]
for h in headers:wrapper._finalize_file_after(h);assert h['sha256_after']==h['sha256_before']==h['git_blob_sha256']
assert all(sha(p)==v for p,v in hashes.items());assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after']for x in receipt['sources']);receipt['headers']=headers;receipt['uncredited_dependencies']=uncredited;receipt['producer_extension']='T3537 explicit baseline header capture before/after actual compile; no header delta';receipt['receipt_digest_sha256']=wrapper.compute_receipt_digest(receipt);rp.write_text(json.dumps(receipt,indent=2));shutil.copyfile(obj,O/obj.name)
nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
def api(p):return {l.split()[-1] for l in subprocess.check_output([nm,'-g','--defined-only',str(p)],text=True).splitlines()if ' T lift_'in l}
a=api(R/'out/t3179/backend.cpp.o');b=api(O/obj.name);assert a==b,(a-b,b-a)
sel=json.loads((R/'out/t3264/link-selection.json').read_text());assert sha(R/'out/t3264/link-selection.json')=='88140f67c9ea1a0ab29736504afff3b758d92062f9520d6e802ad2e36bd34f9e'
archive=Path(sel['archive']['archive']);assert sha(archive)==sel['archive']['archive_sha256'];dest=O/'libvideocore-t3537.a';shutil.copyfile(archive,dest);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';subprocess.run([ar,'r',str(dest),str(O/obj.name)],check=True)
# Compare every member in a single sequential pass per archive, preserving all inherited hashes.
def members(path):
 result={};names=b''
 with path.open('rb')as f:
  assert f.read(8)==b'!<arch>\n'
  while True:
   h=f.read(60)
   if not h:break
   assert len(h)==60 and h[58:]==b'`\n';n=h[:16].decode().strip();size=int(h[48:58]);data=f.read(size);assert len(data)==size
   if size%2:f.read(1)
   if n=='//':names=data;continue
   if n in ['/','/SYM64/']:continue
   if n.startswith('/')and n[1:].isdigit():i=int(n[1:]);n=names[i:names.index(b'/\n',i)].decode()
   else:n=n.rstrip('/')
   assert n not in result,n;result[n]=hashlib.sha256(data).hexdigest()
 return result
am,bm=members(archive),members(dest);assert am.keys()==bm.keys();changes=[k for k in am if am[k]!=bm[k]];assert changes==['backend.cpp.o'],changes;assert bm['backend.cpp.o']==sha(O/obj.name)
(O/'archive-members.json').write_text(json.dumps(dict(control=am,candidate=bm,changed=changes),indent=2))
row=dict(task='T3537',status='EXPERIMENTAL_SWITCH_OBJECT_AND_ARCHIVE_READY_NOT_SYNC_PASS',source_commit=C,baseline_backend_commit=BASE,source_sha256=sha(src),member='backend.cpp.o',path=str(O/obj.name),sha256=sha(O/obj.name),receipt=str(rp),receipt_sha256=sha(rp),archive=str(dest),archive_sha256=sha(dest),baseline_archive=str(archive),baseline_archive_sha256=sha(archive),archive_member_count=len(bm),changed_members=changes,exports=sorted(b),header_count=len(headers),header_delta=False,consumers='Only backend.cpp.o rebuilt. Exact F4 layout/headers preserved; all other archive members unchanged by hash; inherited source-to-object provenance not re-accredited.',risk='T3519 suspended ASC producer can be consumed before recording closure. Accepted experimental risk under #882/P52; no synchronization PASS, no physical result.',compile_command=cmd,identity_macro='R0V3_SOURCE_COMMIT deliberately retained from control flags; compiled source identity is source_commit/receipt, not this inherited diagnostic macro.',gates_pending=['E2 separate NRO composition using T3264 autonomous OFF control objects; 100 s, progress, save and automatic exit','Final check_nro, incremental ISA and single review after final link','Physical control/candidate comparison in ms/publication; no credited saving before measurement'],nro_created=False)
(O/'objects.json').write_text(json.dumps(row,indent=2));print(row['status']);print('headers',len(headers),'archive members',len(bm),'changed',changes,flush=True)
