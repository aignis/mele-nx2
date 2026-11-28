#!/usr/bin/env python3
"""Recover T590 by inventorying and linking existing inputs without modifying them."""
from pathlib import Path
import argparse,hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--checkpoint',type=Path,default=Path('/home/icasula/e1-t590-native-inputs/out/t285'));p.add_argument('--link',action='store_true');a=p.parse_args()
out=ROOT/'out/t721';out.mkdir(parents=True,exist_ok=True);src=a.checkpoint
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
video=json.loads((src/'compile-results.json').read_text());support=json.loads((src/'support/results.json').read_text())
assert all(x['rc']==0 for x in video+support)
objects=sorted((src/'host').glob('*.o'))+[Path(x['object']) for x in video+support]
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
