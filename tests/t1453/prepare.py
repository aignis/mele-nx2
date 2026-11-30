#!/usr/bin/env python3
"""T1453 (registro permanente): stage exact 122 inputs and final GPU delta; never link."""
import hashlib,json,shutil,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed')
BASE=Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve')
GPU=BASE.parent/'124-terminal-gpu-fixed'
CONTRACT=BASE.parent/'124-terminal-interface/terminal_record.h'
BASE_COMMIT='474b5ca6d3203dd9edf70b730bdb56584e59720d'
GPU_SHA='1bd38d9098b9bd60d4c29809362b3e9509833eef2ef61ae57510741241a5f671'
AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for part in iter(lambda:f.read(4*1024*1024),b''): h.update(part)
 return h.hexdigest()
def read(path): return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def write(path,v): Path(path).write_text(json.dumps(v,indent=2)+'\n')
def members(path):
 b=Path(path).read_bytes(); assert b[:8]==b'!<arch>\n'; pos=8; table=b''; result={}
 while pos<len(b):
  h=b[pos:pos+60]; assert h[58:60]==b'`\n'; n=int(h[48:58]); name=h[:16].decode().strip(); data=b[pos+60:pos+60+n]; pos+=60+n+n%2
  if name=='//': table=data; continue
  if name=='/': continue
  name=table[int(name[1:]):].split(b'/\n')[0].decode() if name.startswith('/') else name.rstrip('/')
  assert name not in result; result[name]=hashlib.sha256(data).hexdigest()
 return result
BLOCKED=BASE.parent/'124-terminal-prepared'
def inventory(root): return {str(p.relative_to(root)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(root.rglob('*')) if p.is_file()}
blocked_before=inventory(BLOCKED)
subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',BASE_COMMIT,'HEAD'],check=True)
assert subprocess.check_output(['git','-C',str(ROOT),'merge-base',BASE_COMMIT,'HEAD'],text=True).strip()==BASE_COMMIT
identity=read(BASE/'identity-effective.json'); gpu=read(GPU/'receipt.json')
assert sha(BASE/'identity-effective.json')==gpu['reference122_identity_sha256']
assert identity['build_id']==gpu['base122_build']=='33571c7e6a31ff2b3d885eb54f5625e4'
for name,info in read(BASE/'receipt.json')['files'].items():
 if name.endswith(('.nro','-nx2.elf','.map')): assert sha(BASE/name)==info['sha256'],name
assert sha(GPU/'libshadps4_videocore_sw2.a')==gpu['archive_sha256']==GPU_SHA
assert sha(CONTRACT)==gpu['terminal_interface_sha256']==sha(GPU/'source/terminal_record.h')
assert sha(GPU/'terminal_gpu_snapshot.h')==gpu['terminal_provider_contract_sha256']
archives={}
for path,expected in identity['effective_archives'].items():
 assert sha(path)==expected,path
 archives[path]=expected
oldlib=Path(next(p for p in archives if p.endswith('/libshadps4_videocore_sw2.a')))
a=members(oldlib); b=members(GPU/oldlib.name); assert a.keys()==b.keys()
blockedlib=BASE.parent/'124-terminal-gpu/libshadps4_videocore_sw2.a'
assert sha(blockedlib)==gpu['blocked_archive_sha256']=='52b6964e083744a58ff7d7bf14517a742fcfd214d6e3cc03a191dd2275814e43'
blocked_members=members(blockedlib)
assert b.keys()==blocked_members.keys()
fixed_vs_blocked=[n for n in b if b[n]!=blocked_members[n]]
assert fixed_vs_blocked==['src__video_core__buffer_cache__buffer.cpp.o']
for line in (GPU/'SHA256SUMS').read_text().splitlines():
 expected,n=line.split('  ',1); assert sha(GPU/n)==expected,n
oldsource=BASE.parent/'124-terminal-gpu/source'
source_changed=[str(p.relative_to(GPU/'source')) for p in (GPU/'source').rglob('*') if p.is_file() and (not (oldsource/p.relative_to(GPU/'source')).exists() or p.read_bytes()!=(oldsource/p.relative_to(GPU/'source')).read_bytes())]
assert set(source_changed)=={'t196_buffer_diag.cpp','terminal_gpu.h'}
provider=(GPU/'source/t196_buffer_diag.cpp').read_text(encoding='utf-8-sig').split('extern "C" size_t lift_terminal_gpu_snapshot',1)[1].split('extern "C" void lift_terminal_gpu_initialized',1)[0]
assert 'T514::Capture' not in provider and provider.count('budget_lock.test_and_set')==1
assert provider.index('budget_lock.test_and_set')<provider.index('const auto b=T514::budget;')<provider.index('budget_lock.clear')<provider.index('T198::Capture')
assert 'TerminalGPU::Unavailable' in provider
changed={n for n in a if a[n]!=b[n]}; assert changed=={o['member'] for o in gpu['objects']} and len(changed)==5
for o in gpu['objects']: assert b[o['member']]==o['sha256']==sha(GPU/o['member'])
for p,expected in identity['corpus'].items(): assert sha(p)==expected,p
symbols=subprocess.check_output([AR+'nm','-A','--defined-only',str(GPU/oldlib.name)],text=True,stderr=subprocess.DEVNULL)
providers=[l for l in symbols.splitlines() if l.endswith(' lift_terminal_gpu_snapshot')]
assert len(providers)==1 and ' T lift_terminal_gpu_snapshot' in providers[0] and 'buffer.cpp.o:' in providers[0],providers
OUT.mkdir(exist_ok=True); inputs=OUT/'candidate-inputs'; inputs.mkdir(exist_ok=True)
shutil.copytree(GPU,inputs/'gpu',dirs_exist_ok=True,ignore=shutil.ignore_patterns('check'))
shutil.copy2(CONTRACT,inputs/'terminal_record.h')
shutil.copy2(BASE/'test-preset.json',OUT/'test-preset.json')
for name in ['identity-effective.json','source-object-binding.json','archive-members.json','link-command.json','unwinder-map.txt']:
 shutil.copy2(BASE/name,OUT/('reference122-'+name))
configs=inputs/'configs/off'; configs.mkdir(parents=True,exist_ok=True)
for p,info in identity['configs'].items():
 assert sha(p)==info['sha256'] and Path(p).read_bytes().hex()==info['bytes']
 target=configs/Path(p).name
 if target.exists(): assert target.read_bytes()==Path(p).read_bytes()
 shutil.copy2(p,target)
# Pin every native runtime object to the exact effective 122 receipt, without invoking make.
oldbuild=Path('/home/icasula/e2-t1422-compose122/runtime/switch/build-122-memory-recovery-ME1')
newbuild=ROOT/'runtime/switch/build-124-terminal-record-ME1'; newbuild.mkdir(exist_ok=True)
for name,expected in identity['runtime'].items():
 assert sha(oldbuild/name)==expected,name
 shutil.copy2(oldbuild/name,newbuild/name)
 if (oldbuild/(Path(name).stem+'.d')).exists(): shutil.copy2(oldbuild/(Path(name).stem+'.d'),newbuild/(Path(name).stem+'.d'))
write(OUT/'runtime-reference.json',identity['runtime'])
write(OUT/'archive-members.json',dict(reference=a,candidate=b,changed=sorted(changed),unchanged=len(a)-len(changed)))
write(OUT/'preparation.json',dict(task='T1453 (registro permanente)',status='PREPARED; FINAL RUNTIME REQUIRED; NOT LINKED',base_commit=BASE_COMMIT,base_nro_sha256=sha(BASE/'122-memory-recovery-ME1.nro'),base_elf_sha256=sha(BASE/'122-memory-recovery-ME1-nx2.elf'),worktree=str(ROOT),branch='e2/t1453-fixed124',base_integration_ref=identity['integration_base'],gpu_commit=gpu['commit'],gpu_archive_sha256=GPU_SHA,gpu_archive=str(inputs/'gpu'/oldlib.name),gpu_changed_members=sorted(changed),gpu_unchanged_members=len(a)-len(changed),gpu_strong_provider=providers,terminal_contract_sha256=sha(CONTRACT),runtime_objects_preserved=len(identity['runtime']),corpus_objects_verified=len(identity['corpus']),protected_archives=archives,private_libgcc_sha256=identity['private_libgcc_sha256'],private_unwind_sha256=identity['private_unwind_sha256'],test_preset_sha256=sha(OUT/'test-preset.json'),runtime_delivery_expected=str(BASE.parent/'124-terminal-runtime-fixed'),runtime_integrated=False,linked=False,unit_tests_repeated=False,console=False,FTP=False,final_link_requirements=['Final E1 runtime package required; verify contract and source/object receipt before consuming.','GPU snapshot: exactly one strong definition from GPU buffer.cpp.o in map and final ELF; weak fallback must not win.','Verify effective lift_terminal_record and clock destinations from GPU call sites and heartbeat; verify durable journal descriptor/path independent of diagnostic switch.','Preserve exact 122 driver/T1370/private unwinder/preset and profiler OFF; incorporate no 123.','Clean run-link, check_nro, ELF/NRO binding, review and ISA approval before any delivery.']))
write(OUT/'gpu-substitution.json',dict(status='PASS',blocked_library_sha256=sha(blockedlib),fixed_library_sha256=GPU_SHA,changed_vs_blocked=fixed_vs_blocked,unchanged_vs_blocked=len(b)-len(fixed_vs_blocked),source_changes_vs_blocked=sorted(source_changed),gpu_receipt_commit=gpu['commit'],provenance_note='Producer receipt retains original T1445 commit; correction bound by fixed package SHA256SUMS, build recipe, compile command, source and object hashes; no claim that inherited commit alone includes fix.',provider='One try-lock attempt; unavailable on contention; release before driver snapshot; no blocking T514::Capture.',runtime='Final fixed runtime required; previous terminal runtime not consumed.'))
assert blocked_before==inventory(BLOCKED),'Blocked candidate changed during preparation'
write(OUT/'blocked-preserved.json',dict(status='PASS',root=str(BLOCKED),files=blocked_before,comparison='All files byte-identical before/after preparation; no writes to blocked directory.'))
shutil.copy2(__file__,OUT/'prepare.py')
manifest={str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='preparation-files.json'}
write(OUT/'preparation-files.json',manifest)
print('PASS preparation:',len(changed),'GPU changed;',len(a)-len(changed),'GPU unchanged;',len(identity['runtime']),'runtime objects;',len(identity['corpus']),'corpus objects; NOT LINKED')
