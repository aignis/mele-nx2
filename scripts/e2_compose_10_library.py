"""Frozen candidate 10 private archive with executed compile/dependency receipts."""
from pathlib import Path
import concurrent.futures,hashlib,json,os,shutil,subprocess,sys,time
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
out=Path(sys.argv[1]).resolve();out.mkdir(exist_ok=True);overlay=Path(os.environ.get('T8_OVERLAY_ROOT',str(r/'out/candidate10-overlay'))).resolve();u=Path('/home/icasula/e3-t5-f952-20261123/upstream');base=r/'out/candidate09-library-closure/libshadps4_videocore_sw2.a'
assert abi.sha(base)=='95376f42a46b9068630e18a283ae27152323340c1fad4d965f6c097431ac6168'
old=Path('/home/icasula/e1-b5-finalclose-build-20261124');records=json.loads((old/'commands.json').read_text());command=next(x['command'] for x in records if '-c'in x['command'] and x['command'][0].endswith('aarch64-none-elf-g++'));cc=command[0];flags=[x.replace(str(old),str(overlay)).replace('/home/icasula/e1-console-crash/renderer/switch_videocore/include',str(r/'renderer/switch_videocore/include')) for x in command[1:command.index('-c')]]
flags[:0]=['-I'+str(overlay/'include'),'-I'+str(overlay/'src'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(r/'renderer/switch_videocore/abi'),'-I'+str(u/'externals/sirit/src'),'-DT8_GC_PREVENTIVE']
assert '-O2'in flags and not any(x in flags for x in ['-O3','-DT8_BUFFER_GC_HOST_TEST'])
source_manifest=json.loads(Path('/home/icasula/e3-t8-videocore-20261123/source-manifest.json').read_text());sources={}
for rel in source_manifest['video_core']+source_manifest['shader']+source_manifest['sirit']:
 sources[rel.replace('/','__')+'.o']=next(p for p in [overlay/rel,u/rel] if p.is_file())
sources.update({'backend.cpp.o':r/'renderer/switch_videocore/abi/backend.cpp','platform.o':r/'renderer/switch_videocore/platform.cpp','io_file.o':u/'src/common/io_file.cpp','recursive_lock.o':u/'src/common/recursive_lock.cpp','number_utils.o':u/'src/common/number_utils.cpp','src__common__spin_lock.cpp.o':u/'src/common/spin_lock.cpp'})
(out/'objects').mkdir(exist_ok=True);(out/'receipts').mkdir(exist_ok=True);(out/'logs').mkdir(exist_ok=True);results=[];start=time.monotonic()
def compile_one(item):
 name,source=item;target=out/'objects'/name;receipt=out/'receipts'/(name+'.json');cmd=[cc,*flags,'-c',str(source),'-o',str(target)];begin=time.monotonic()
 try:
  if receipt.exists() and target.exists():
   saved=json.loads(receipt.read_text())
   if saved['command']==cmd and saved['object_sha256']==abi.sha(target) and all(Path(p).is_file() and abi.sha(p)==h for p,h in saved['dependencies'].items()):
    return {'member':name,'source':str(source),'object':str(target),'receipt':str(receipt),'sha256':abi.sha(target),'command':cmd,'elapsed':time.monotonic()-begin,'rc':0,'cached_valid_receipt':True}
  abi.capture(cmd,str(r),str(receipt));return {'member':name,'source':str(source),'object':str(target),'receipt':str(receipt),'sha256':abi.sha(target),'command':cmd,'elapsed':time.monotonic()-begin,'rc':0}
 except Exception as e:
  (out/'logs'/(name+'.log')).write_text(str(e));return {'member':name,'rc':1,'error':str(e)[-3000:],'elapsed':time.monotonic()-begin}
print('COMPILING',len(sources),'O2 objects',flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
 for result in pool.map(compile_one,sources.items()):
  results.append(result);(out/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(len(results),result['member'],result['rc'],round(result['elapsed'],2),flush=True)
if any(x['rc']for x in results):raise SystemExit(1)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';names=subprocess.check_output([ar,'t',base],text=True).splitlines();assert len(names)==len(set(names))==185;assert set(sources)<=set(names)
lib=out/'libshadps4_videocore_sw2.a';shutil.copy2(base,lib);subprocess.run([ar,'r',lib,*[out/'objects'/n for n in sources]],check=True);subprocess.run([ar,'s',lib],check=True);assert subprocess.check_output([ar,'t',lib],text=True).splitlines()==names
members=[]
for name in names:
 raw=subprocess.check_output([ar,'p',lib,name]);h=hashlib.sha256(raw).hexdigest()
 if name in sources:assert h==abi.sha(out/'objects'/name);members.append({'name':name,'sha256':h,'source':str(sources[name]),'receipt':str(out/'receipts'/(name+'.json'))})
 else:
  assert raw==subprocess.check_output([ar,'p',base,name]);members.append({'name':name,'sha256':h,'external_package':'accepted09 third-party glslang/miniz/spdlog, named member unchanged','base_archive_sha256':abi.sha(base)})
manifest={'archive':str(lib),'sha256':abi.sha(lib),'bytes':lib.stat().st_size,'members':members,'rebuilt':len(sources),'unchanged_named_third_party_members':len(names)-len(sources),'elapsed_seconds':time.monotonic()-start,'flags':flags};(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('ARCHIVE_READY',manifest['sha256'],manifest['bytes'],round(manifest['elapsed_seconds'],1),flush=True)
