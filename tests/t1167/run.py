"""Exact 06d7dbdf AArch64 allocator/composer under QEMU; no physical GPU claim."""
from pathlib import Path
import subprocess,json,sys,hashlib,shutil,urllib.request,os,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
R=Path(__file__).resolve().parents[2];T=R/'tests/t1167';O=Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=False)
D='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';V=O/'vulkan.o';rows=[]
def run(c):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,timeout=90);rows.append(dict(command=list(map(str,c)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert p.returncode==0,p.stderr
# Extract rather than pipe binary through text.
with V.open('wb') as f:subprocess.run([D+'ar','p','/opt/devkitpro/portlibs/switch2/lib/libouncevk.a','vulkan.o'],stdout=f,check=True)
for n,c in json.loads((R/'tests/t1166/abi-sections.json').read_text()).items():
 b=O/(n+'.bin');run([D+'objcopy','--dump-section','.text.'+n+'='+str(b),V]);assert hashlib.sha256(b.read_bytes()).hexdigest()==c['sha256']
run(['python3',R/'tests/t1166/coverage.py',V,O/'coverage.json'])
names=['nvkmd_nvgpu_native_arena_alloc_reclaimable','nvkmd_nvgpu_native_arena_release','nvkmd_nvgpu_native_arena_finish','nvkmd_nvgpu_native_batch_prepare','nvkmd_nvgpu_native_submit_once_endpoint']
run([D+'objcopy','--remove-section=.init_array','--remove-section=.fini_array','--localize-symbol=sysconf','--localize-symbol=posix_memalign',*['--globalize-symbol='+n for n in names],V,O/'driver-test.o'])
instruction_identity={}
for name in ['nvkmd_nvgpu_native_arena_alloc','nvkmd_nvgpu_native_arena_alloc_reclaimable','nvkmd_nvgpu_native_arena_release','nvkmd_nvgpu_native_arena_finish','nvkmd_nvgpu_native_batch_prepare','nvkmd_nvgpu_native_batch_prepare_waits','nvkmd_nvgpu_native_batch_prepare_sources','nvkmd_nvgpu_semaphore_probe_encode','nvkmd_nvgpu_native_submit_once_endpoint']:
 before=O/'before.bin';after=O/'after.bin'
 run([D+'objcopy','--dump-section','.text.'+name+'='+str(before),V]);run([D+'objcopy','--dump-section','.text.'+name+'='+str(after),O/'driver-test.o']);assert before.read_bytes()==after.read_bytes()
 instruction_identity[name]=hashlib.sha256(before.read_bytes()).hexdigest()
(O/'instruction-identity.json').write_text(json.dumps(instruction_identity,indent=2)+'\n')
# Only the test copy changes symbol visibility/initialization roots; production
# archive and every tested instruction section remain byte-identical.
S=O/'source';S.mkdir()
for n,h in json.loads((R/'tests/t1159/source-contract.json').read_text()).items():
 p=S/n;p.write_bytes(urllib.request.urlopen('https://raw.githubusercontent.com/ouncebrew/ouncevk/06d7dbdf8346325a171c117bf29414724f10a8b2/src/nouveau/vulkan/nvkmd/nvgpu/'+n).read());assert hashlib.sha256(p.read_bytes()).hexdigest()==h

H=R/'renderer/switch_videocore/slm';shim=O/'shim';shim.mkdir();(shim/'switch.h').write_text('#pragma once\n#include <stdint.h>\ntypedef uint32_t Result; typedef struct GsvSync GsvSync;\n')
CXX=[D+'g++','-x','c++','-std=c++17','-O2','-g','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-DSLM_ARENA_TEST','-nostdinc++','-isystem','/usr/aarch64-linux-gnu/include','-isystem','/usr/include/c++/13','-isystem','/usr/include/x86_64-linux-gnu/c++/13','-I'+str(shim),'-I'+str(H),'-I'+str(S)]
baseline_credit=os.environ.get('T1167_BASELINE_CREDIT')=='1'
arena_source=H/'arena.cpp'
base_arena=subprocess.check_output(['git','-C',R,'show','06ef47b05:renderer/switch_videocore/slm/arena.cpp'],text=True)
assert base_arena.replace('s.serial,s.bytes,0);s={};','s.serial,s.charged?s.bytes:0,0);s={};')==arena_source.read_text()
if baseline_credit:
 arena_source=O/'before-arena.cpp';arena_source.write_text(base_arena)
objects=[]
for name,source in [('positive',T/'positive.cpp'),('hooks',H/'hooks.cpp'),('arena',arena_source),('wrappers',H/'wrappers.cpp')]:
 obj=O/(name+'.o');run([*CXX,'-c',source,'-o',obj]);objects.append(obj)
obj=O/'tap.o';run(['aarch64-linux-gnu-gcc','-std=c11','-O2','-ffunction-sections','-fdata-sections','-D__SWITCH__','-DME1_T1149_SLM_PROBE=1','-I'+str(R/'runtime/switch/source'),'-c',R/'runtime/switch/source/ouncevk_channel_tap.c','-o',obj]);objects.append(obj)
run(['aarch64-linux-gnu-gcc',*objects,O/'driver-test.o','-Wl,--gc-sections,--wrap=malloc,--wrap=calloc,--wrap=aligned_alloc,--wrap=realloc,--wrap=free,--wrap=nvIoctl,--wrap=nvIoctl2','-o',O/'positive'])
if baseline_credit:
 p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(O/'positive')],capture_output=True,text=True,timeout=30)
 assert p.returncode!=0 and 'withdrawn_bytes==4096' in p.stderr
 (O/'baseline-credit.json').write_text(json.dumps(dict(status='EXPECTED_FAILURE_REPRODUCED',returncode=p.returncode,stderr=p.stderr,source_commit='06ef47b05',failure='baseline record incorrectly logs 4096 credit despite no charge'),indent=2)+'\n');print('PASS baseline credit regression reproduced after positive callback; old diary overstates credit');sys.exit(0)
run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',O/'positive']);host=json.loads(rows[-1]['stdout']);(O/'host-positive.json').write_text(json.dumps(host,indent=2)+'\n')
assert host['callback_sends']==host['submits']==1 and host['error']==0 and host['baseline']==host['finished'] and host['peak']<host['limit']
# Native production inputs and the previously validated lavapipe harness have
# identical shader, initial words and oracle. Execute A anew, never B.
import re,struct,os
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
P=Path('/home/icasula/e3-t1166/out/host-suite/semantics');previous=json.loads((P/'result.json').read_text())
for n in ['control.spv','private.spv','trial']:assert sha(P/n)==previous['artifacts'][n]
for n,h in previous['files'].items():assert sha(R/n)==h
modules=(H/'modules.h').read_text();match=re.search(r'Control\[\]=\{(.*?)\};',modules,re.S);assert match
words=[int(x,16) for x in re.findall(r'0x([0-9a-fA-F]+)u',match[1])];spirv=struct.pack('<'+'I'*len(words),*words);assert spirv==(P/'control.spv').read_bytes()
assert (H/'oracle.h').read_bytes()==(R/'tests/t1147/oracle.h').read_bytes()
normalize=lambda s:re.sub(r'\s+','',s)
seed_loop='for(uint32_t i=0;i<32;++i){words[i]=0x9e3779b9u*(i+1);words[32+i]=0xdeadbeefu;}'
for f in [H/'native.cpp',R/'tests/t1147/trial.cpp']:
 text=normalize(f.read_text());assert normalize(seed_loop) in text and 'vkCmdDispatch(cmd,1,1,1);' in text and 'words[32+i]!=SlmTrial::Expected(' in text
seeds=[0x9e3779b9*(i+1)&0xffffffff for i in range(32)];expected=[]
for seed in seeds:
 x=seed
 for i in range(128):x=(x*1664525+1013904223)&0xffffffff
 expected.append(x)
initial=struct.pack('<64I',*(seeds+[0xdeadbeef]*32));answer=struct.pack('<64I',*(seeds+expected));(O/'initial.bin').write_bytes(initial);(O/'expected.bin').write_bytes(answer);(O/'control.spv').write_bytes(spirv)
icd=Path('/usr/share/vulkan/icd.d/lvp_icd.json');env=dict(os.environ,VK_ICD_FILENAMES=str(icd),MESA_SHADER_CACHE_DISABLE='true');env.pop('T1147_FAULT',None)
p=subprocess.run([str(P/'trial'),'A',str(P/'control.spv'),str(P/'private.spv')],capture_output=True,text=True,env=env,timeout=30);assert p.returncode==0 and 'PASS host semantics arm=A' in p.stdout and 'OUTPUT_INVALIDATE' in p.stderr,(p.stdout,p.stderr)
lavapipe=dict(status='PASS',fresh_execution=True,arm='A',stdout=p.stdout,stderr=p.stderr,returncode=p.returncode,shader_sha256=hashlib.sha256(spirv).hexdigest(),initial_sha256=hashlib.sha256(initial).hexdigest(),expected_sha256=hashlib.sha256(answer).hexdigest(),trial_sha256=sha(P/'trial'),icd_sha256=sha(icd),oracle_sha256=sha(H/'oracle.h'),native_instructions_or_SLM_proven=False,observer_arena_path_exercised=False)
(O/'lavapipe.json').write_text(json.dumps(lavapipe,indent=2)+'\n')
production=Path('/mnt/v/masseffect/me1-sw2/out/t1166');receipt=json.loads((production/'receipt.json').read_text())
source_delta=[n for n,h in receipt['files'].items() if sha(H/n)!=h];assert source_delta==['arena.cpp']
assert sha(Path('/opt/devkitpro/portlibs/switch2/lib/libouncevk.a'))==receipt['driver_sha256']
result=dict(task='T1167 (puerta positiva del control)',status='PASS host and lavapipe only',source_commit=subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip(),base_t1166_library_sha256=receipt['library_sha256'],production_source_delta=source_delta,correction='kind 15 reports zero credit for pre-window uncharged records; actual accounting unchanged',driver_sha256=receipt['driver_sha256'],instrumented_host=dict(status='PASS',path='exact AArch64 composer + arena + native submit encoder/reply validation + real tap + active observers',ipc='fixture callback; no Horizon IPC',owner_tls='fixtures',command_qmd_native_program='A-shaped SLM-zero CPU fixture; no NVIDIA shader execution',callback_sends=host['callback_sends'],submits=host['submits'],error=host['error'],peak=host['peak'],limit=host['limit'],finished_live=host['finished'],baseline_live=host['baseline'],retirement='real arena release and metadata free; no GPU completion claim'),lavapipe=lavapipe,horizon=dict(status='PENDING',GPU_completion=False,native_program_execution=False,arm_B_enabled=False,guest_started=False),artifacts={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file() and p.suffix not in ['.o']})
if len(sys.argv)>2:
 candidate_path=Path(sys.argv[2]);candidate=json.loads(candidate_path.read_text());assert sha(candidate_path.parent/'libshadps4_videocore_sw2.a')==candidate['library_sha256']
 for n,h in candidate['files'].items():assert sha(H/n)==h
 result.update(candidate_library_sha256=candidate['library_sha256'],candidate_receipt_sha256=sha(candidate_path))
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS positive A through original submit + real tap, callback=1 submits=1 error=0; budget retired; fresh A lavapipe PASS; Horizon PENDING')
