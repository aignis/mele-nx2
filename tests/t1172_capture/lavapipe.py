"""T1271 (reproduccion de captura real), reusing T1172's Vulkan runner.

Oracle is pinned to SHA256 ee909f90...2933ab3, not the program name:
LocalSize=64; i=(WorkgroupId.x << 6)+LocalInvocationId.x. Binding 0
uint32 at packed offset 0 provides N. For i <= N a float is loaded from
binding 1; it is stored in binding 2 only if i < push.ud_6 (byte 16).
Packed byte offsets come from push byte 80; shader shifts them right by 2.
All value operations (load, composite, shuffle, extract, store) preserve bits:
https://docs.vulkan.org/spec/latest/appendices/spirvenv.html
These operations must not flush subnormals, even with DenormFlushToZero.
NaNs are rejected because signaling-to-quiet conversion is permitted.
The CPU oracle checks source loads even for threads that do not store.

Original descriptor spans are disjoint. This logical-addressing module uses
only set 0 descriptors, never physical pointers. Compact offsets preserve
accessed bytes and aliases for this dispatch, but do not exercise the original
1.3/2.6 GiB offsets or the Horizon arena, driver, guest writers or crash.
Success uses all original bytes; witness XORs only initial destination bytes,
explicitly separate from the real capture, because source and destination
happen to be identical in the captured inputs. Both must match in full.

Run in Ubuntu: python3 tests/t1172_capture/lavapipe.py OUTPUT CAPTURE_DIRECTORY
--producer selects the preserved T1172 producer (source recipes/dependencies).
Never rebuild or replace its production archive. No captures enter git.
"""
from pathlib import Path
import subprocess,json,sys,os,hashlib,shutil
import argparse
ap=argparse.ArgumentParser();ap.add_argument('output');ap.add_argument('capture');ap.add_argument('--producer',default='/home/icasula/e3-t1172-capture');ap.add_argument('--runner',type=Path);ap.add_argument('--mutated-source',action='store_true');args=ap.parse_args()
R=Path(__file__).resolve().parents[2];T=R/'tests/t1172_capture';P=Path(args.producer).resolve()
O=Path(args.output).resolve();O.mkdir(parents=True,exist_ok=False)
C=Path(args.capture).resolve();TREE=P/'out/final/tree';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
# The CPU oracle is valid only for this inspected module, not shader-name matches.
assert sha(C/'effective.spv')=='ee909f9068db7480ecc912e4fdb0aaa52058e3e09f02b5878568b4f6d2933ab3'
assert (C/'complete').read_bytes()==b'1\n'
expected={}
for line in (C/'hashes').read_text().splitlines():
 n,algorithm,h,_,length=line.split();assert algorithm=='sha1'
 data=(C/n).read_bytes();assert len(data)==int(length) and hashlib.sha1(data).hexdigest()==h,n
 expected[n]=sha(C/n)
assert set(expected)=={'effective.spv','push.bin','cs-regs.bin','profile.bin','metadata.txt','binding-0.bin','binding-1.bin','binding-2.bin'}
receipt=json.loads((P/'out/final/receipt.json').read_text())
for n,h in receipt['changed_sources'].items():assert sha(TREE/n)==h,n
rows=[]
def run(c,env=None):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,env=env,timeout=180);rows.append(dict(command=list(map(str,c)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr));(O/'commands.json').write_text(json.dumps(rows,indent=2)+'\n');assert p.returncode==0,p.stderr[-8000:];return p
# Preserve original library and recipe identity; source transforms are test-only.
lib=P/'out/final/libshadps4_videocore_sw2.a';before=sha(lib)
assert before=='09e7d778cf82cf3fe82f3cffd2275b90ffa051b5bb15aab967c2d20809638b20'
S=O/'shim';(S/'video_core/renderer_vulkan').mkdir(parents=True);(S/'common').mkdir()
shutil.copyfile(T/'lavapipe_boundary.h',S/'video_core/renderer_vulkan/vk_instance.h')
(S/'common/assert.h').write_text('#pragma once\n#include <cassert>\n#define ASSERT(x) assert(x)\n#define ASSERT_MSG(x,...) assert(x)\n#define UNREACHABLE_MSG(...) std::abort()\n#define UNREACHABLE() std::abort()\n')
# Select the exact Switch scheduler body on host without claiming Horizon platform services.
src=TREE/'video_core/renderer_vulkan/vk_scheduler.cpp';s=src.read_text();old='#include <unordered_map>\n#ifdef __SWITCH__';assert s.count(old)==1
(O/'scheduler.cpp').write_text(s.replace(old,'#include <unordered_map>\n#if 1 // T1172 host validates Switch scheduler body'))
recipe=json.loads(next((P/'out/final').glob('*vk_scheduler*.json')).read_text())
incs=[x for x in recipe if x.startswith('-I') and '/opt/' not in x]
flags=['/usr/bin/clang++-19','-std=c++23','-O1','-g','-pthread','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-DME1_HOST_IMPORT_BUFFERS=1','-DT577_ENABLE=1','-DT1172_CAPTURE_LAVAPIPE','-DT1059_TEST_IO','-ffunction-sections','-fdata-sections','-I'+str(S),*incs,'-include',S/'video_core/renderer_vulkan/vk_instance.h']
objects=[]
for n,p in [('scheduler',O/'scheduler.cpp'),('master',TREE/'video_core/renderer_vulkan/vk_master_semaphore.cpp'),('pool',TREE/'video_core/renderer_vulkan/vk_resource_pool.cpp'),('main',args.runner or T/'lavapipe.cpp')]:
 obj=O/(n+'.o');run([*flags,'-c',p,'-o',obj]);objects.append(obj)
run(['gcc','-ffunction-sections','-fdata-sections','-c',P/'tests/t1132/writer.c','-I'+str(P/'runtime/switch/source'),'-o',O/'writer.o'])
run(['clang++-19',*objects,O/'writer.o','-pthread','-ldl','-Wl,--gc-sections,--wrap=write,--wrap=fsync,--wrap=close','-o',O/'capture'])
env=dict(os.environ,VK_ICD_FILENAMES='/usr/share/vulkan/icd.d/lvp_icd.json',MESA_SHADER_CACHE_DISABLE='true')
w=O/'witness';w.mkdir();run([O/'capture',w,'witness',C],env)
witness=json.loads((w/'result.json').read_text());assert witness['changed_destination_bytes']>0 and not witness['real_inputs']
d=O/'success';d.mkdir();run([O/'capture',d,'success',C],env)
result=json.loads((d/'result.json').read_text())
assert result['status']=='PASS' and result['dispatches']==1
assert (d/'after-binding-2.bin').read_bytes()==(d/'expected.bin').read_bytes()
for i in (0,1):
 original=(C/f'binding-{i}.bin').read_bytes()
 wanted=bytes(x^0x5a for x in original) if args.mutated_source and i==1 else original
 assert (d/f'after-binding-{i}.bin').read_bytes()==wanted
assert sha(lib)==before
assert all(sha(C/n)==h for n,h in expected.items())
(O/'receipt.json').write_text(json.dumps(dict(status='PASS',result=result,witness=witness,capture=str(C),inputs_sha256=expected,library_sha256=before,library_unchanged=True,sources={str(p):sha(p) for p in [T/'lavapipe.cpp',T/'lavapipe.py',T/'lavapipe_boundary.h',src,TREE/'t351_host_import.h',TREE/'t1141_wait.h',TREE/'t1172_capture.h']},limits=['descriptor-equivalent compact placement; original arena offsets not preserved','host imported memory and real Switch scheduler body with host Instance adapter','no Horizon execution, full renderer, guest concurrency or crash reproduction','validation layers not enabled'],outputs={str(p.relative_to(O)):sha(p) for folder in (d,w) for p in folder.iterdir() if p.is_file()}),indent=2)+'\n')
print('PASS real captured inputs, complete destination and unchanged inputs; not crash reproduction')
