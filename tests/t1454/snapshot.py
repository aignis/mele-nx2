"""T1454 (snapshot completo): static final-ELF/object and credited capacity proofs."""
from pathlib import Path
import struct,json,hashlib
from elfutil import O,ELF,b,ss,syms,data,resolve,signed,page
G=O.parent/'124-terminal-gpu-fixed'; F=O.parent/'124-terminal-runtime-fixed'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def object_binding(path,name):
 raw=Path(path).read_bytes();off=struct.unpack_from('<Q',raw,40)[0];z,n=struct.unpack_from('<HH',raw,58);sections=[struct.unpack_from('<IIQQQQIIQQ',raw,off+i*z) for i in range(n)]
 symbol=None
 for sec in sections:
  if sec[1]!=2:continue
  st=sections[sec[6]];strings=raw[st[4]:st[4]+st[5]]
  for pos in range(sec[4],sec[4]+sec[5],sec[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',raw,pos)
   if no and strings[no:strings.index(0,no)].decode()==name:symbol=(idx,val,size)
 assert symbol,name
 idx,val,size=symbol;sec=sections[idx];a=bytearray(raw[sec[4]+val:sec[4]+val+size]);v,finalsize,info,finalidx=syms[name];assert finalsize==size
 c=bytearray(data(v,size));relocs=[]
 for sec in sections:
  if sec[1]!=4 or sec[7]!=idx:continue
  for pos in range(sec[4],sec[4]+sec[5],sec[9]):
   ro,ri,addend=struct.unpack_from('<QQq',raw,pos)
   if val<=ro<val+size:
    width=8 if (ri&0xffffffff)==257 else 4;local=ro-val;a[local:local+width]=bytes(width);c[local:local+width]=bytes(width);relocs.append(hex(local))
 assert a==c,('Linked body differs outside explicit ELF relocations',name)
 return dict(symbol=name,address=hex(v),bytes=size,object=str(path),object_sha256=sha(path),normalized_code_sha256=hashlib.sha256(a).hexdigest(),relocation_offsets=relocs)
def calls(name):
 addr,size,_,_=syms[name];rows=[]
 for off,(w,) in enumerate(struct.iter_unpack('<I',data(addr,size-size%4))):
  if w&0x7c000000==0x14000000:
   pc=addr+off*4;target=resolve(pc+signed(w&0x3ffffff,26)*4);names=[n for n,s in syms.items() if s[0]==target and not n.startswith('$')];rows.append(dict(pc=hex(pc),target=hex(target),names=names))
 return rows
def require(rows,name):assert any(name in r['names'] for r in rows),name
fmt='_ZN11TerminalGPU6FormatEPcmRKNS_6ValuesE';obj=G/'src__video_core__buffer_cache__buffer.cpp.o';record=F/'objects/lift_terminal_record.o'
bindings=[object_binding(obj,'lift_terminal_gpu_snapshot'),object_binding(obj,fmt),object_binding(record,'lift_terminal_heartbeat_once'),object_binding(record,'lift_terminal_record')]
pcalls=calls('lift_terminal_gpu_snapshot');hcalls=calls('lift_terminal_heartbeat_once');require(pcalls,fmt);require(hcalls,'lift_terminal_gpu_snapshot');require(hcalls,'lift_terminal_record')
source=(G/'source/t196_buffer_diag.cpp').read_text(encoding='utf-8-sig').split('extern "C" size_t lift_terminal_gpu_snapshot',1)[1].split('extern "C" void lift_terminal_gpu_initialized',1)[0]
assert 'T514::Capture' not in source and source.count('budget_lock.test_and_set')==1
assert source.index('budget_lock.test_and_set')<source.index('const auto b=T514::budget;')<source.index('budget_lock.clear')<source.index('T198::Capture')
assert 'TerminalGPU::Unavailable' in source
formatter=(G/'source/terminal_gpu.h').read_text(encoding='utf-8-sig').split('inline size_t Format',1)[1]
frozen=(F/'tests/t1452/formatter/terminal_gpu.h').read_text(encoding='utf-8-sig').split('inline size_t Format',1)[1]
assert formatter==frozen,'Formatter must match tested fixture exactly'
start=b.index(b'gpu_valid=%u scope=VMA_admission_including_inflight ');literal=b[start:b.index(0,start)].decode();assert all(key in literal for key in ['gc_total=%llu/%llu/%llu','gc_host=%llu/%llu/%llu','gc_legacy=%llu/%llu/%llu'])
sec=next(s for s in ss if s[1]!=8 and s[4]<=start<s[4]+s[5]);assert not sec[2]&1;literaladdr=sec[3]+start-sec[4]
addr,size,_,_=syms[fmt];pages={};refs=[]
for off,(w,) in enumerate(struct.iter_unpack('<I',data(addr,size))):
 pc=addr+off*4
 if w&0x9f000000==0x90000000:pages[w&31]=page(pc,w)
 if w&0xffc00000==0x91000000 and ((w>>5)&31) in pages:
  target=pages[(w>>5)&31]+((w>>10)&4095)
  if target==literaladdr:refs.append(hex(pc))
assert refs,'Linked formatter must reference the full GC format literal'
evidence=json.loads((F/'receipt.json').read_text());v=evidence['verification'];caps=evidence['capacities'];assert v['status']=='PASS' and v['max_gpu']<caps['gpu'] and v['max_payload']<caps['payload'] and v['max_record']<caps['record']
sink=(F/'source/lift_terminal_record.c').read_text();assert 'char gpu[LIFT_TERMINAL_GPU_CAPACITY]' in sink and 'for(size_t i=0;i<n;i++)byte(&t,gpu[i])' in sink
result=dict(status='PASS',ELF_sha256=sha(ELF),bindings=bindings,provider_calls=pcalls,heartbeat_calls=hcalls,provider='Single budget try-lock attempt; returns unavailable on contention; release before independent driver samples. Final ELF body equals corrected producer object outside explicit relocation slots.',formatter_literal=dict(address=hex(literaladdr),references=refs,text=literal),capacity=caps,credited_E1_verification=dict(receipt_sha256=sha(F/'receipt.json'),case_count=len(v['cases']),max_gpu=v['max_gpu'],max_payload=v['max_payload'],max_record=v['max_record'],formatter_identical=True),pipeline='Corrected provider -> exact tested formatter with gc_total/gc_host/gc_legacy -> full-byte heartbeat payload -> enlarged permanent record -> write/fsync (terminal-binding.json).',tests_repeated=False,physical=False)
(O/'snapshot-binding.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS nonwaiting provider, final object bodies, full GC formatter literal, snapshot-to-sink capacities; no unit tests repeated')

import subprocess
with (O/'snapshot-calls.dis').open('w') as stream:
 subprocess.run(['/usr/bin/llvm-objdump-19','-d','--disassemble-symbols=lift_terminal_gpu_snapshot,lift_terminal_heartbeat_once,_ZN11TerminalGPU6FormatEPcmRKNS_6ValuesE',str(ELF)],stdout=stream,check=True)
