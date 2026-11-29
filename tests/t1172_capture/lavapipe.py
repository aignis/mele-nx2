"""Extend T1076 lavapipe harness with T1172 capture; never rebuild production archive."""
from pathlib import Path
import subprocess,json,sys,os,hashlib,shutil
R=Path(__file__).resolve().parents[2];T=R/'tests/t1172_capture';O=Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=False)
TREE=R/'out/final/tree';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert subprocess.check_output(['git','-C',R,'rev-parse','1c6d0e01'],text=True).strip()=='1c6d0e019d09fc1d13011700f13d54e83da2d19b'
receipt=json.loads((R/'out/final/receipt.json').read_text())
for n,h in receipt['changed_sources'].items():assert sha(TREE/n)==h,n
assert (TREE/'t1172_capture.h').read_bytes()==(R/'renderer/switch_videocore/diagnostics/t1172/capture.h').read_bytes()
rows=[]
def run(c,env=None):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,env=env,timeout=180);rows.append(dict(command=list(map(str,c)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert p.returncode==0,p.stderr[-8000:];return p
# Preserve original library and recipe identity; source transforms are test-only.
lib=R/'out/final/libshadps4_videocore_sw2.a';before=sha(lib)
assert before=='09e7d778cf82cf3fe82f3cffd2275b90ffa051b5bb15aab967c2d20809638b20'
S=O/'shim';(S/'video_core/renderer_vulkan').mkdir(parents=True);(S/'common').mkdir()
shutil.copyfile(T/'lavapipe_boundary.h',S/'video_core/renderer_vulkan/vk_instance.h')
(S/'common/assert.h').write_text('#pragma once\n#include <cassert>\n#define ASSERT(x) assert(x)\n#define ASSERT_MSG(x,...) assert(x)\n#define UNREACHABLE_MSG(...) std::abort()\n#define UNREACHABLE() std::abort()\n')
# Select the exact Switch scheduler body on host without claiming Horizon platform services.
src=TREE/'video_core/renderer_vulkan/vk_scheduler.cpp';s=src.read_text();old='#include <unordered_map>\n#ifdef __SWITCH__';assert s.count(old)==1
(O/'scheduler.cpp').write_text(s.replace(old,'#include <unordered_map>\n#if 1 // T1172 host validates Switch scheduler body'))
recipe=json.loads(next((R/'out/final').glob('*vk_scheduler*.json')).read_text())
incs=[x for x in recipe if x.startswith('-I') and '/opt/' not in x]
flags=['/usr/bin/clang++-19','-std=c++23','-O1','-g','-pthread','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-DME1_HOST_IMPORT_BUFFERS=1','-DT577_ENABLE=1','-DT1172_CAPTURE_LAVAPIPE','-DT1059_TEST_IO','-ffunction-sections','-fdata-sections','-I'+str(S),*incs,'-include',S/'video_core/renderer_vulkan/vk_instance.h']
objects=[]
for n,p in [('scheduler',O/'scheduler.cpp'),('master',TREE/'video_core/renderer_vulkan/vk_master_semaphore.cpp'),('pool',TREE/'video_core/renderer_vulkan/vk_resource_pool.cpp'),('main',R/'tests/t1076/vk_lavapipe_test.cpp')]:
 obj=O/(n+'.o');run([*flags,'-c',p,'-o',obj]);objects.append(obj)
run(['gcc','-ffunction-sections','-fdata-sections','-c',R/'tests/t1132/writer.c','-I'+str(R/'runtime/switch/source'),'-o',O/'writer.o'])
run(['clang++-19',*objects,O/'writer.o','-pthread','-ldl','-Wl,--gc-sections,--wrap=write,--wrap=fsync,--wrap=close','-o',O/'capture'])
shutil.copyfile('/mnt/v/masseffect/me1-sw2/out/t1172/candidate.spv',O/'effective.spv')
env=dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',MESA_SHADER_CACHE_DISABLE='true')
for mode in ['success','tail','max','wait','journal','invalidate','read','write','fsync','marker','bounds','unconfirmed']:
 d=O/mode;d.mkdir();run([O/'capture',d,mode,O/'effective.spv'],env)
 result=json.loads((d/'result.json').read_text());assert not result['writers_frozen_by_capture'] and not result['concurrency_proven_absent']
 if mode in ['success','tail','max']:
  cap=d/'dispatch-input-9472';run(['python3',T/'verify.py',cap,d/'cpu.log'])
  import struct
  control=struct.unpack('<I',(cap/'binding-0.bin').read_bytes())[0]
  push=(cap/'push.bin').read_bytes();ud6=struct.unpack_from('<I',push,16)[0]
  source_bytes=(cap/'binding-1.bin').read_bytes();expected=bytearray((cap/'binding-2.bin').read_bytes())
  for i in range(min(256,ud6,control+1)):expected[4*i:4*i+4]=source_bytes[4*i:4*i+4]
  assert bytes(expected)==(d/'output.bin').read_bytes()==(d/'expected.bin').read_bytes()
  assert (cap/'binding-0.bin').read_bytes()==(d/'prepared-control.bin').read_bytes()[:4]
  assert source_bytes==(d/'prepared-source.bin').read_bytes()[:len(source_bytes)]
  assert (cap/'binding-2.bin').read_bytes()==(d/'prepared-destination.bin').read_bytes()
  assert (cap/'effective.spv').read_bytes()==(O/'effective.spv').read_bytes()
  assert 'concurrency guest CPU writers not frozen' in (cap/'metadata.txt').read_text()
  (d/'offline-oracle.json').write_text(json.dumps(dict(status='PASS',source='persisted files only',test_inputs='SYNTHETIC; not incident inputs',N=control,ud6=ud6,output_sha256=sha(d/'output.bin'),expected_sha256=hashlib.sha256(expected).hexdigest(),concurrency_proven_absent=False),indent=2)+'\n')
 else:
  assert not result['accepted'] and result['dispatches']==0
  p=subprocess.run(['python3',str(T/'verify.py'),str(d/'dispatch-input-9472'),str(d/'cpu.log')],capture_output=True,text=True)
  assert p.returncode!=0

assert sha(lib)==before
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',base_commit='1c6d0e019d09fc1d13011700f13d54e83da2d19b',library_sha256=before,library_unchanged=True,test_inputs='SYNTHETIC GPU preparation; not incident inputs',scheduler='exact Switch body with host-only Instance handle adapter and debug/assert/thread services',scheduler_transform='single preprocessor selector, no function body changes',horizon='PENDING',validation_layers='not installed; no validation-layer claim',coverage_limits=['no full Rasterizer/BufferCache or guest execution','no incident inputs or runtime permutation binding','host Instance handles and no-op debug/assert/thread services','Horizon cache invalidation and SD commit not exercised','CPU writers are not frozen; complete is pre-dispatch persistence only','Vulkan API call observation, not native GPU command capture','wait error injected after a successful real wait; invalidate error injected at dispatcher'],cases={mode:json.loads((O/mode/'result.json').read_text()) for mode in ['success','tail','max','wait','journal','invalidate','read','write','fsync','marker','bounds','unconfirmed']},test_sources={str(p.relative_to(R)):sha(p) for p in [T/'lavapipe.cpp',T/'lavapipe.py',T/'lavapipe_boundary.h',R/'tests/t1076/vk_lavapipe_test.cpp',R/'tests/t1132/writer.c',R/'runtime/switch/source/lift_session.c']},sources={str(p):sha(p) for p in [src,TREE/'t351_host_import.h',TREE/'t1141_wait.h',TREE/'t1172_capture.h',TREE/'t1059_shader_capture.h']},artifacts={str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file() and p.suffix not in ['.o']}),indent=2)+'\n')
print('PASS real Switch scheduler + lavapipe imported arena + capture writer')
