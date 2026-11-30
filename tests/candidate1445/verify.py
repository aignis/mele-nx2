import sys,json,hashlib,subprocess
from pathlib import Path
def members(p):
 b=p.read_bytes();assert b[:8]==b'!<arch>\n';pos=8;table=b'';out={}
 while pos<len(b):
  h=b[pos:pos+60];n=int(h[48:58]);name=h[:16].decode().strip();data=b[pos+60:pos+60+n];pos+=60+n+n%2
  if name=='//':table=data;continue
  if name=='/':continue
  name=table[int(name[1:]):].split(b'/\n')[0].decode() if name.startswith('/') else name.rstrip('/')
  assert name not in out;out[name]=hashlib.sha256(data).hexdigest()
 return out
O=Path(sys.argv[1]);B=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/candidate-inputs/libshadps4_videocore_sw2.a');R=Path('/home/icasula/e2-t1404-merged/source');P='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
a=members(B);b=members(O/B.name);assert a.keys()==b.keys();changed=[n for n in a if a[n]!=b[n]];receipt=json.loads((O/'receipt.json').read_text());assert set(changed)=={v['member'] for v in receipt['objects']} and len(changed)==5
bindings=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve/source-object-binding.json').read_text())
for row in bindings:
 if row['member'] in changed:assert a[row['member']]==row['object_sha256']
for n in ['t514_budget.h','t249_oom_retry.h','texture_cache.cpp','tile_manager.cpp','gc1403.h']:
 assert (O/'source'/n).read_bytes()==(R/n).read_bytes(),n
s=(O/'source/t196_buffer_diag.cpp').read_text();assert s.index('TerminalGPU::Reservation')<s.index('Blackbox116::Dump("reserve_minus2"')
s=(O/'source/image.cpp').read_text();assert s.index('TerminalGPU::Image')<s.index('// Query only after the first OOM')<s.index('T249::CreateWithRetry')
provider=(O/'source/t196_buffer_diag.cpp').read_text().split('extern "C" size_t lift_terminal_gpu_snapshot',1)[1].split('extern "C" void lift_terminal_gpu_initialized',1)[0]
assert all(x not in provider for x in ['vkGet','wait','vmaGet','vmaCalculate','lift_terminal_record','new ','malloc'])
symbols=subprocess.check_output([P+'nm','-C','--defined-only',str(O/'src__video_core__buffer_cache__buffer.cpp.o')],text=True);assert ' T lift_terminal_gpu_snapshot' in symbols and ' T lift_terminal_gpu_initialized' in symbols
(O/'verification.json').write_text(json.dumps(dict(status='PASS',changed=changed,unchanged=len(a)-len(changed),provider='single strong buffer.cpp.o; CPU-only',protected_policy_sources='byte-identical to 122',recording='unconditional; failure before recovery'),indent=2));print('PASS',len(changed),'changed,',len(a)-len(changed),'unchanged; CPU-only provider; pre-recovery hooks')
