#!/usr/bin/env python3
"""Build current runtime sources in an isolated snapshot against verified T543 B1.
The original host main.c and lift_cpu_fault.c are preserved. Linux startup is
an explicit GNU --wrap hook calling the real lift_patch_imports and renderer.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'out/t285';BUILD=OUT/'host';BUILD.mkdir(exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('--runtime-source',type=Path,default=Path('/home/icasula/e2-integration-me1'));p.add_argument('--qemu-inputs',type=Path,default=Path('/home/icasula/e2-integration-me1/out/t543-qemu'));a=p.parse_args()
source=a.runtime_source;snapshot=OUT/'runtime-source'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if not snapshot.exists():
 manifest=[]
 for rel in ['runtime/host','runtime/bare','runtime/switch/source']:
  for path in (source/rel).rglob('*'):
   if not path.is_file() or path.suffix not in ['.c','.cpp','.h','.hpp','.S','.s','.sed','.inc'] and path.name!='Makefile':continue
   if any(part.startswith(('build','out')) for part in path.relative_to(source/rel).parts[:-1]):continue
   dst=snapshot/path.relative_to(source);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,dst)
   manifest.append(dict(path=str(path),snapshot=str(dst),sha256=sha(path)))
 for rel in ['scripts/gen_fast_trampoline.py','scripts/patch_pm4_driver.py','scripts/patch_dispatch_counter.py','scripts/cpu_abi.py','tools/gen_filelist.py']:
  dst=snapshot/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source/rel,dst)
 (OUT/'runtime-source-inputs.json').write_text(json.dumps(manifest,indent=2))
 makefile=snapshot/'runtime/host/Makefile';text=makefile.read_bytes().decode("utf-8")
 needle='# Use the bounded platform HLE';assert needle in text
 block='''VC_LINUX ?= 0
ifeq ($(VC_LINUX)$(VC_MOCK),11)
$(error VC_LINUX and VC_MOCK are mutually exclusive)
endif
ifeq ($(VC_LINUX),1)
CFLAGS += -DLIFT_VIDEOCORE -DME1_HOST_VC_LINUX
OBJS += lift_videocore_bridge vc_dispatch_test vc_dispatch_trampoline linux_runtime_start
RENDER_STATS := 1
endif
'''
 text=text.replace(needle,block+needle,1)
 text=text.replace('$(TARGET): $(OFILES) $(CORPUS) |','$(TARGET): $(OFILES) $(CORPUS) $(VC_OBJECTS) |')
 text=text.replace('$(sort $(OFILES)) -Wl,--start-group','$(sort $(OFILES)) $(VC_OBJECTS) -Wl,--start-group')
 text=text.replace('-Wl,--end-group $(CORPUS)','-Wl,--end-group $(CORPUS) $(VC_LIBS)')
 text+='\n$(BUILD)/linux_runtime_start.o: linux_runtime_start.c | $(BUILD)\n\t$(CC) $(CFLAGS) -c $< -o $@\n'
 makefile.write_text(text)
 shutil.copyfile(ROOT/'tests/t285_phase1/linux_runtime_start.c',snapshot/'runtime/host/linux_runtime_start.c')
for rel in ['runtime/host/main.c','runtime/switch/source/lift_cpu_fault.c']:
 assert sha(snapshot/rel)==sha(source/rel),'Preserve '+rel
shutil.copyfile(a.qemu_inputs/'bench/mock-build/filelist.txt',BUILD/'filelist.txt')
corpus=sorted((a.qemu_inputs/'corpus').glob('*.o'));assert len(corpus)==466
results=json.loads((OUT/'compile-results.json').read_text());assert len(results)==len(json.loads((OUT/'sources.json').read_text())) and all(x['rc']==0 for x in results)
support=json.loads((OUT/'support/results.json').read_text());assert all(x['rc']==0 for x in support)
objects=[x['object'] for x in results]+[x['object'] for x in support]
sysroot=OUT/'sysroot';lib=sysroot/'usr/lib/aarch64-linux-gnu';llvm=sysroot/'usr/lib/llvm-19/lib'
glslang=list((OUT/'glslang').rglob('*.a'))
cmd=['make','-C',str(snapshot/'runtime/host'),'-j2','all','BUILD='+str(BUILD),'TARGET='+str(BUILD/'lift-host'),'ARTIFACT_ROOT='+str(a.qemu_inputs/'bench/artifacts'),'CORPUS='+' '.join(map(str,corpus)),'VC_LINUX=1','VC_MOCK=0','HOST_ROOT=assets','OODLE=1','HEAP=1','HOST_AUDIO_PACED=1','T257=1','JOBDUMP=1','EXTRA_CFLAGS=-DLIFT_SYNC_CHECKS -DLIFT_NATIVE_2CORE -DLIFT_T73_SIX_CORE -DLIFT_LOADING_MEMORY','VC_OBJECTS='+' '.join(objects),'VC_LIBS=-Wl,--start-group '+' '.join(map(str,glslang))+' -lc++ -lc++abi -lc++experimental -lm -ldl -lvulkan -l:libz.so.1 -Wl,--end-group',f'LDFLAGS=--sysroot={sysroot} -pthread -no-pie -Wl,--gc-sections,--wrap=read,--wrap=write,--wrap=memset,--wrap=lift_patch_imports -L{lib} -L{llvm} -Wl,-rpath-link,{lib} -Wl,-rpath-link,{llvm} -Wl,-Map={BUILD}/lift-host.map']
(OUT/'runtime-command.json').write_text(json.dumps(cmd,indent=2))
with (OUT/'runtime-build.log').open('w') as log:rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT).returncode
print('runtime',rc,flush=True);raise SystemExit(rc)
