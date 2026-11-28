#!/usr/bin/env python3
"""Recover T590 by inventorying and linking existing inputs without modifying them."""
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil,concurrent.futures,shlex
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--checkpoint',type=Path,default=Path('/home/icasula/e1-t590-native-inputs/out/t285'));p.add_argument('--link',action='store_true');p.add_argument('--fix-owned-window',action='store_true');p.add_argument('--fix-srt',action='store_true');p.add_argument('--fix-dirty-scanner',action='store_true');a=p.parse_args()
out=ROOT/'out/t721';out.mkdir(parents=True,exist_ok=True);src=a.checkpoint
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
video=json.loads((src/'compile-results.json').read_text());support=json.loads((src/'support/results.json').read_text())
assert all(x['rc']==0 for x in video+support)
objects=sorted((src/'host').glob('*.o'))+[Path(x['object']) for x in video+support]
overlay=src/'overlay';flags=json.loads((src/'flags.json').read_text());overrides={}
if a.fix_srt:
 overlay=out/'overlay'
 if not overlay.exists():shutil.copytree(src/'overlay',overlay,symlinks=True)
 header=overlay/'shader_recompiler/ir/passes/srt_runtime.h'
 text=header.read_text().replace('#ifdef __SWITCH__','#if defined(__SWITCH__) || defined(T285_ARENA)').replace('#ifndef __SWITCH__','#if !defined(__SWITCH__) && !defined(T285_ARENA)')
 if header.read_text()!=text:header.write_text(text)
 flags=[x.replace(str(src/'overlay'),str(overlay)) for x in flags]
if a.fix_dirty_scanner:
 assert a.fix_srt,'Use the isolated overlay'
 header=overlay/'t8_dirty_scanner.h';text=header.read_text().replace('#ifdef __SWITCH__','#if defined(__SWITCH__) || defined(T285_ARENA)')
 if header.read_text()!=text:header.write_text(text)
if a.fix_owned_window:
 # T285 Context owns its headless WindowSDL; it must not copy the NULL caller.
 backend=overlay/'backend.cpp';text=backend.read_text()
 old='#ifdef __SWITCH__\n  Common::PSFAttributes attributes{};'
 assert text.count(old)==1 or text.count(old.replace("__SWITCH__","T285_ARENA"))==1
 text=text.replace(old,'#ifdef T285_ARENA\n  Common::PSFAttributes attributes{};',1)
 patched=out/'backend.cpp'
 if not patched.exists() or patched.read_text()!=text:patched.write_text(text)
 if a.fix_srt and (overlay/'backend.cpp').read_text()!=text:(overlay/'backend.cpp').write_text(text)
 overrides['backend.cpp']=patched
jobs=[]
for row in video:
 original=Path(row['source']);dep=Path(row['object']).with_suffix('.d')
 affected=dep.exists() and ((a.fix_srt and 'shader_recompiler/ir/passes/srt_runtime.h' in dep.read_text()) or (a.fix_dirty_scanner and 't8_dirty_scanner.h' in dep.read_text()))
 if original.name not in overrides and not affected:continue
 source=overrides.get(original.name,original)
 if source.is_relative_to(src/'overlay'):source=overlay/source.relative_to(src/'overlay')
 obj=out/('rebuilt-'+Path(row['object']).name)
 cmd=['/usr/bin/clang++-19',*flags,'-MF',str(obj.with_suffix('.d')),'-c',str(source),'-o',str(obj)]
 jobs.append(dict(original=row['object'],source=str(source),object=str(obj),command=cmd))
previous=json.loads((out/'rebuild-results.json').read_text()) if (out/'rebuild-results.json').exists() else []
previous={x['object']:x for x in previous}
def compile_one(job):
 obj=Path(job['object']);dep=obj.with_suffix('.d');old=previous.get(str(obj))
 if old and old['command']==job['command'] and obj.exists() and dep.exists():
  deps=shlex.split(dep.read_text().replace('\\\n',' '))[1:]
  if deps and all(Path(x).exists() and Path(x).stat().st_mtime_ns<=obj.stat().st_mtime_ns for x in deps):
   job['rc']=0;job['cached']=True;return job
 with Path(job['object']).with_suffix('.log').open('w') as log:result=subprocess.run(job['command'],stdout=log,stderr=log)
 job['rc']=result.returncode;print('COMPILE',Path(job['source']).name,result.returncode,flush=True);return job
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(compile_one,jobs))
(out/'rebuild-results.json').write_text(json.dumps(results,indent=2));assert all(x['rc']==0 for x in results)
replacements={Path(x['original']):Path(x['object']) for x in results}
objects=[replacements.get(x,x) for x in objects]
corpus=sorted(Path('/home/icasula/e2-integration-me1/out/t543-qemu/corpus').glob('*.o'));assert len(corpus)==466
libs=sorted((src/'glslang').rglob('*.a'))
files=objects+corpus+libs
inventory=[dict(path=str(x),bytes=x.stat().st_size,sha256=sha(x)) for x in files]
(out/'link-inputs.json').write_text(json.dumps(inventory,indent=2))
print('INPUTS',len(objects),'runtime/renderer/support objects;',len(corpus),'adapted guest objects;',len(libs),'libraries',flush=True)
if not a.link:raise SystemExit(0)
# The failed T590 command requested three nonexistent syscall/libc wrappers.
# Keep only the implemented startup hook. No object is recompiled here.
sysroot=src/'sysroot';lib=sysroot/'usr/lib/aarch64-linux-gnu';llvm=sysroot/'usr/lib/llvm-19/lib'
binary=out/'lift-host';linkmap=out/'lift-host.map'
cmd=['aarch64-linux-gnu-gcc','--sysroot='+str(sysroot),'-pthread','-no-pie','-Wl,--gc-sections,--wrap=lift_patch_imports','-L'+str(lib),'-L'+str(llvm),'-Wl,-rpath-link,'+str(lib),'-Wl,-rpath-link,'+str(llvm),'-Wl,-Map='+str(linkmap),'-o',str(binary),*map(str,objects),'-Wl,--start-group','-lgcc','-lgcc_eh','-lc','-Wl,--end-group',*map(str,corpus),'-Wl,--start-group',*map(str,libs),'-lc++','-lc++abi','-lc++experimental','-lm','-ldl','-lvulkan','-l:libz.so.1','-Wl,--end-group']
(out/'link-command.json').write_text(json.dumps(cmd,indent=2))
with (out/'link.log').open('w') as log:result=subprocess.run(cmd,stdout=log,stderr=log)
assert result.returncode==0,'See '+str(out/'link.log')
for item in inventory:assert sha(Path(item['path']))==item['sha256'],'Input modified'
resources=dict(backend='vulkan',vc_mock=False,host_root='assets/',binary=str(binary),sysroot=str(sysroot),guest_image='/home/icasula/e2-integration-me1/out/t579-qemu/bench/guest_image.bin',filelist=str(src/'host/filelist.txt'),link_map=str(linkmap))
resources['sha256']={k:sha(Path(resources[k])) for k in ['binary','guest_image','filelist','link_map']}
(out/'resources.json').write_text(json.dumps(resources,indent=2))
print('LINK_PASS',binary,flush=True)
