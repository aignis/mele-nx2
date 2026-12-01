import hashlib,json,subprocess,shutil
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2/out/132-cpu-memory-probe')
HERE=Path(__file__).resolve().parent
ROOT.mkdir(exist_ok=True,parents=True)
src=ROOT/'source';src.mkdir(exist_ok=True)
for n in ['copy132.h','probe132.cpp','check.cpp','main132.cpp','build.py']:shutil.copy2(HERE/n,src/n) if HERE!=src else None
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
base=Path('/mnt/v/masseffect/me1-sw2/out/t1383-backing-probe')
r=json.loads((base/'compose-recipe.json').read_text());c=r['objects'][0]['command'].copy()
if '-include' in c:
 i=c.index('-include');del c[i:i+2]
c[c.index('-c')+1]=str(src/'probe132.cpp');c[c.index('-o')+1]=str(ROOT/'probe132.o')
if '-MF' in c:c[c.index('-MF')+1]=str(ROOT/'probe132.o.d')
c[1:1]=['-I'+str(src),'-fno-builtin-memcpy']
with (ROOT/'compile.log').open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
maincmd=c.copy();maincmd[1:1]=['-I/opt/devkitpro/libnx/include'];maincmd[maincmd.index('-c')+1]=str(src/'main132.cpp');maincmd[maincmd.index('-o')+1]=str(ROOT/'main132.o');maincmd[maincmd.index('-MF')+1]=str(ROOT/'main132.o.d')
with (ROOT/'main-compile.log').open('w') as f:subprocess.run(maincmd,stdout=f,stderr=f,check=True)
subprocess.run(['g++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fno-builtin-memcpy',str(src/'check.cpp'),'-o',str(ROOT/'host-check')],check=True)
subprocess.run([str(ROOT/'host-check')],check=True,timeout=20)
prefix='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
(ROOT/'probe132.disassembly.txt').write_bytes(subprocess.check_output([prefix+'objdump','-drC',str(ROOT/'probe132.o')]))
(ROOT/'probe132.symbols.txt').write_bytes(subprocess.check_output([prefix+'nm','-C',str(ROOT/'probe132.o')]))
driver=Path('/mnt/v/masseffect/me1-sw2/out/t1373-compose119/driver')
files=[{'path':str(x.relative_to(driver)),'size':x.stat().st_size,'sha256':sha(x)} for x in sorted(driver.rglob('*')) if x.is_file()]
recipe=json.loads((ROOT/'compose-recipe.json').read_text())
recipe['harness']={'source':str(src/'main132.cpp'),'object':str(ROOT/'main132.o'),'sha256':sha(ROOT/'main132.o'),'command':maincmd,'opt_in':'sdmc:/switch/me1-cpu-memory-probe.cfg exactly 1 newline','logs':'sdmc:/switch/cpu132/run-<systemtick>.log'}
recipe.update(status='READY_FOR_COMPOSITION_REVIEW_ISA',pending=[],object=str(ROOT/'probe132.o'),object_sha256=sha(ROOT/'probe132.o'),compile_command=c,source_sha256=sha(src/'probe132.cpp'),driver_files=files,controls={'host_64MiB_copy_and_corruption':'PASS','ASan_UBSan_64MiB_copy_and_corruption':'PASS','physical_bandwidth':'NOT_RUN','qemu':'NOT_RUN'},integration={'producer':'/home/icasula/e1-spin-fastpath/src/integration/me1','link':'Link main132.o and probe132.o as standalone libnx main, selected Vulkan driver and standard runtime via integration/me1 toolchain. main132.cpp supplies dispatcher storage/init, enumerates real device extensions and enables external host import only if advertised. No game entry or lift_vc_init. Use existing integration/me1 standalone rules, retain driver below, clean link and record final NRO hash.','deadline':'Probe has cooperative 45 s deadline and independent process watchdog _Exit(124) after 55 s, including blocked driver/SD calls. Incomplete log is failure. Provided main132.cpp also starts a 55 s process watchdog before Vulkan startup and exits on return; physical <60 s remains to verify.','off_default':True,'checks_required':['clean link','check_nro','review','incremental ISA probe132.o plus harness; full ISA if driver/runtime differs']})
(ROOT/'compose-recipe.json').write_text(json.dumps(recipe,indent=2))
for mode in ['on','off']:
 cfg=ROOT/'configs'/mode;cfg.mkdir(parents=True,exist_ok=True);(cfg/'me1-cpu-memory-probe.cfg').write_bytes(b'1\n' if mode=='on' else b'0\n')
(ROOT/'SHA256SUMS').write_text(''.join(sha(x)+'  '+str(x.relative_to(ROOT))+'\n' for x in sorted(ROOT.rglob('*')) if x.is_file() and x.name!='SHA256SUMS'))
print('PASS host controls; Switch object',sha(ROOT/'probe132.o'),'driver files',len(files))
