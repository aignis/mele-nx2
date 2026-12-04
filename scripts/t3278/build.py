from pathlib import Path
import subprocess,tarfile,io,json,hashlib,shutil,sys
R=Path('/mnt/v/masseffect/me1-sw2');G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','e1/t3278-sampler'],text=True).strip();B=Path('/tmp/me1-build/t3278');S=B/'source';S.mkdir(parents=True,exist_ok=True);O=R/'out/t3278';O.mkdir(exist_ok=True,parents=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*10**9
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'runtime/switch','renderer/switch_videocore/include','scripts/t1987'])))as t:t.extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
for name in ['lift_session','lift_profile_integration']:
 src='runtime/switch/source/'+name+'.c';obj=B/(name+'.o');dep=B/(name+'.d')
 cmd=[cc,'-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-D__SWITCH__','-DLIFT_VIDEOCORE','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I'+str(S/'runtime/switch/source'),'-I'+str(S/'runtime/switch/profiler'),'-MMD','-MF',str(dep),'-c',str(S/src),'-o',str(obj)]
 probe=cmd.copy();probe[probe.index('-c')]='-M';subprocess.run(probe,check=True,capture_output=True)
 paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[]
 for path in paths:
  q=Path(path).resolve()
  if q.is_file() and q.is_relative_to(S) and q!=S/src:headers.append((q.relative_to(S).as_posix(),str(q)))
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name+'.o',receipt_path=str(O/(name+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=c,sources=[(src,str(S/src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S))
 (O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 shutil.copyfile(obj,O/obj.name)
print('PASS Switch objects with source/header receipts',c)
