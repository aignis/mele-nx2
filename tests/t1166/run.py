"""Exact 06d7dbdf AArch64 allocator/composer under QEMU; no physical GPU claim."""
from pathlib import Path
import subprocess,json,sys,hashlib,shutil,urllib.request
R=Path(__file__).resolve().parents[2];T=R/'tests/t1166';O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=False)
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';V=O/'vulkan.o';rows=[]
def run(c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=90);rows.append(dict(command=list(map(str,c)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert p.returncode==0,p.stderr
# Extract rather than pipe binary through text.
with V.open('wb') as f:subprocess.run([D+'ar','p','/opt/devkitpro/portlibs/switch2/lib/libouncevk.a','vulkan.o'],stdout=f,check=True)
for n,c in json.loads((T/'abi-sections.json').read_text()).items():
 b=O/(n+'.bin');run([D+'objcopy','--dump-section','.text.'+n+'='+str(b),V]);assert hashlib.sha256(b.read_bytes()).hexdigest()==c['sha256']
run(['python3',T/'coverage.py',V,O/'coverage.json'])
names=['nvkmd_nvgpu_native_arena_alloc_reclaimable','nvkmd_nvgpu_native_arena_release','nvkmd_nvgpu_native_arena_finish','nvkmd_nvgpu_native_batch_prepare']
run([D+'objcopy','--remove-section=.init_array','--remove-section=.fini_array','--localize-symbol=sysconf','--localize-symbol=posix_memalign',*['--globalize-symbol='+n for n in names],V,O/'driver-test.o'])
# Only the test copy changes symbol visibility/initialization roots; production
# archive and every tested instruction section remain byte-identical.
S=O/'source';S.mkdir()
for n,h in json.loads((R/'tests/t1159/source-contract.json').read_text()).items():
 p=S/n;p.write_bytes(urllib.request.urlopen('https://raw.githubusercontent.com/ouncebrew/ouncevk/06d7dbdf8346325a171c117bf29414724f10a8b2/src/nouveau/vulkan/nvkmd/nvgpu/'+n).read());assert hashlib.sha256(p.read_bytes()).hexdigest()==h
# Stage zero: exact98 observer code, real host composer/arena/tap, no head/flush.
H=R/'renderer/switch_videocore/slm'
for name in ['hooks','wrappers']:
 p=O/('baseline-'+name+'.cpp');p.write_text(subprocess.check_output(['git','-C',R,'show','41bae74f:renderer/switch_videocore/slm/'+name+'.cpp'],text=True))
old=[]
for name in ['native_batch','native_arena','semaphore_probe']:
 obj=O/('baseline-'+name+'.o');run(['cc','-std=c11','-O1','-g','-fsanitize=address,undefined','-I'+str(S),'-c',S/('nvkmd_nvgpu_'+name+'.c'),'-o',obj]);old.append(obj)
obj=O/'baseline-tap.o';run(['cc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DME1_T1149_SLM_PROBE=1','-I'+str(R/'runtime/switch/source'),'-c',R/'runtime/switch/source/ouncevk_channel_tap.c','-o',obj]);old.append(obj)
run(['g++','-std=c++17','-O1','-g','-ffunction-sections','-fdata-sections','-fsanitize=address,undefined','-I'+str(S),'-I'+str(H),T/'reproduce98.cpp',O/'baseline-hooks.cpp',O/'baseline-wrappers.cpp',*old,'-Wl,--gc-sections,--wrap=nvIoctl,--wrap=nvIoctl2','-o',O/'reproduce98'])
run([O/'reproduce98','tail'])
I=Path('/mnt/v/masseffect/me1-sw2/out/t1164');capture=json.loads((I/'manifest.sha256.json').read_text())
for row in capture['files']:
 p=I/Path(row['local']).name;assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256']
log=(I/'me1-slm.log').read_text();assert 'kind=11 a=0x1920e02 b=0x2 c=0xc018481b' in log and 'kind=10 a=0x8032000 b=0x24 c=0x1 result=-30' in log
CXX=[D+'g++','-x','c++','-std=c++17','-O2','-g','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-DSLM_ARENA_TEST','-nostdinc++','-isystem','/usr/aarch64-linux-gnu/include','-isystem','/usr/include/c++/13','-isystem','/usr/include/x86_64-linux-gnu/c++/13','-I'+str(H),'-I'+str(S)]
objects=[]
for name,source in [('slices',T/'slices.cpp'),('hooks',H/'hooks.cpp'),('arena',H/'arena.cpp'),('wrappers',H/'wrappers.cpp')]:
 obj=O/(name+'.o');run([*CXX,'-c',source,'-o',obj]);objects.append(obj)
obj=O/'tap.o';run(['aarch64-linux-gnu-gcc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DME1_T1149_SLM_PROBE=1','-I'+str(R/'runtime/switch/source'),'-c',R/'runtime/switch/source/ouncevk_channel_tap.c','-o',obj]);objects.append(obj)
run(['aarch64-linux-gnu-gcc',*objects,O/'driver-test.o','-Wl,--gc-sections,--wrap=malloc,--wrap=calloc,--wrap=aligned_alloc,--wrap=realloc,--wrap=free,--wrap=nvIoctl,--wrap=nvIoctl2','-o',O/'slices'])
for mode in ['valid','excess','freed','generation','inaccessible','budget','reused','split','serial','unlocked','budget_cpu','huge','inaccessible_alloc','ledger']:
 run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',O/'slices',mode])
(O/'result.json').write_text(json.dumps(dict(status='PASS',cases=14,baseline98_reproduced=True,baseline_bytes=36,baseline_entries=2,baseline_phase=1,baseline_real_IPC=0,protected_pages=True,exact_AArch64_sections=True,production_driver_modified=False,gpu_ipc_real=False),indent=2)+'\n');print('PASS 14 exact AArch64 allocator/composer/tap cases; CPU only')
