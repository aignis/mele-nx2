"""T1448 (enlace efectivo): final ELF branch/GOT proofs, no execution or patching."""
from pathlib import Path
import struct,json,bisect,subprocess,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-prepared'); ELF=O/'124-terminal-record-ME1-nx2.elf'; b=ELF.read_bytes()
shoff=struct.unpack_from('<Q',b,40)[0]; z,n=struct.unpack_from('<HH',b,58); ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*z) for i in range(n)]
syms={}; allrows=[]
for s in ss:
 if s[1]!=2:continue
 t=ss[s[6]];st=b[t[4]:t[4]+t[5]]
 for off in range(s[4],s[4]+s[5],s[9]):
  no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off)
  if no and idx:
   name=st[no:st.index(0,no)].decode(); syms[name]=(val,size,info,idx);allrows.append((name,val,size,info,idx))
def data(addr,n):
 for s in ss:
  if s[1]!=8 and s[3]<=addr and addr+n<=s[3]+s[5]:return b[s[4]+addr-s[3]:s[4]+addr-s[3]+n]
 raise AssertionError(hex(addr))
def word(addr):return struct.unpack('<I',data(addr,4))[0]
def signed(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def page(pc,w):return (pc&~4095)+(signed(((w>>29)&3)|(((w>>5)&0x7ffff)<<2),21)<<12)
funcs=sorted((v,name,size) for name,v,size,info,idx in allrows if info&15==2 and size); addrs=[v for v,_,_ in funcs]
def caller(addr):
 k=bisect.bisect_right(addrs,addr)-1
 if k>=0 and addr<funcs[k][0]+funcs[k][2]:return funcs[k][1]
 return hex(addr)
entry=syms['_recomp_call_shim']; next_global=min(v for name,v,size,info,idx in allrows if idx==entry[3] and info>>4 in (1,2) and v>entry[0]); funcs.append((entry[0],'_recomp_call_shim',next_global-entry[0])); funcs.sort()
ven={v:name for name,(v,size,info,idx) in syms.items() if name.endswith('_veneer')}
def resolve(addr):
 if addr not in ven:return addr
 w1,w2,w3=struct.unpack('<III',data(addr,12))
 if w1&0x9f00001f==0x90000010 and w2&0xffc003ff==0x91000210 and w3==0xd61f0200:return page(addr,w1)+((w2>>10)&4095)
 raise AssertionError(('unrecognized veneer',ven[addr],hex(addr)))
interest={name:v[0] for name,v in syms.items() if name.startswith(('lift_terminal','_ZN11TerminalGPU5Error')) or name in ['__wrap_abort','lift_abort_finish','lift_crash_report_abort','__wrap_exit','__wrap__exit','__wrap_svcBreak','exit','_exit','svcBreak','write','fsync','__wrap_open','main']}
targets=set(interest.values()); reverse={v:k for k,v in interest.items()}; edges=[]
for addr,name,size in funcs:
 if addr>0xa860000 and name not in ['abort','exit','_exit','__libnx_init','__libnx_exit']:continue
 for off,(w,) in enumerate(struct.iter_unpack('<I',data(addr,size-size%4))):
  if w&0x7c000000!=0x14000000:continue
  pc=addr+off*4; dest=pc+signed(w&0x3ffffff,26)*4
  if dest in ven: dest=resolve(dest)
  if dest in targets:edges.append(dict(caller=name,pc=hex(pc),target=reverse[dest],address=hex(dest)))
(O/'terminal-edges-preliminary.json').write_text(json.dumps(edges,indent=2))
def require(c,t):
 e=[e for e in edges if e['caller']==c and e['target']==t];assert e,(c,t);return e
# One strong provider must be the GPU object, and the heartbeat must call it.
providers=[r for r in allrows if r[0]=='lift_terminal_gpu_snapshot'];assert len(providers)==1 and providers[0][3]>>4==1
require('lift_terminal_heartbeat_once','lift_terminal_gpu_snapshot');require('lift_terminal_heartbeat_once','lift_terminal_record')
for c in ['__wrap_exit','__wrap__exit','__wrap_svcBreak','lift_abort_finish','lift_crash_report_abort','me1_thread_exit','native_entry_body','runtime_thread','host_shim_hit']:require(c,'lift_terminal_values')
require('__wrap_abort','lift_abort_finish');require('__libnx_exception_handler','lift_terminal_fault')
for c in ['lift_terminal_values','lift_terminal_fault','lift_terminal_hle_enter','lift_terminal_hle_leave','lift_terminal_stderr']:require(c,'lift_terminal_record')
require('lift_terminal_record','write');require('lift_terminal_record','fsync');require('lift_terminal_init','__wrap_open')
require('__wrap_exit','exit');require('__wrap__exit','_exit');require('__wrap_svcBreak','svcBreak');require('exit','__wrap__exit');require('abort','__wrap__exit')
require('main','lift_terminal_init');require('main','lift_terminal_start_heartbeat')
require('_recomp_call_shim','lift_terminal_fast_enter');require('_recomp_call_shim','lift_terminal_fast_leave')
require('host_shim_hit','lift_terminal_hle_enter');require('host_shim_hit','lift_terminal_hle_leave')
require('lift_terminal_gpu_initialized','lift_terminal_record')
# CRT places its exit continuation in LR through the GOT before tail-branching to main.
w1,w2=word(0xd4),word(0xd8);assert w1&0x9f00001f==0x9000001e and w2&0xffc003ff==0xf94003de
got=page(0xd4,w1)+((w2>>10)&4095)*8; continuation=struct.unpack('<Q',data(got,8))[0];assert continuation==syms['__wrap_exit'][0]
gpu=[e for e in edges if e['target']=='lift_terminal_record' and e['caller'].startswith('_ZN')]
assert gpu,'GPU calls must reach permanent strong sink'
# Map lines bind strong provider to exact archive member, and preserve private unwinder.
lines=(O/'124-terminal-record-ME1.map').read_text().splitlines(); selected=[]
for i,l in enumerate(lines):
 if any(k in l for k in ['lift_terminal_gpu_snapshot','lift_terminal_record.o','lift_terminal_exit.o','t1417-unwinder-nosve/libgcc.a(unwind-dw2.o)']):selected.extend(lines[max(0,i-1):i+3])
(O/'terminal-map.txt').write_text('\n'.join(selected)+'\n')
assert any('buffer.cpp.o)' in l and '124-terminal-prepared/candidate-inputs/gpu/libshadps4_videocore_sw2.a' in l for l in lines)
assert any('t1417-unwinder-nosve/libgcc.a(unwind-dw2.o)' in l for l in lines)
result=dict(status='PASS',ELF_sha256=hashlib.sha256(b).hexdigest(),gpu_provider=dict(name=providers[0][0],address=hex(providers[0][1]),binding='GLOBAL strong, unique',heartbeat_direct_call=True),crt_exit=dict(instructions=['0xd4','0xd8'],got=hex(got),value=hex(continuation),destination='__wrap_exit'),edges=edges,gpu_record_calls=gpu,semantics='Exact final ELF instructions and GOT. SDK inline SVC or references bound within one SDK object are outside wrapper coverage; no SDK patch.',sink='terminal.log under reserved build/run; bounded O_APPEND write and fsync, independent of diag',unit_tests_repeated=False)
(O/'terminal-binding.json').write_text(json.dumps(result,indent=2)+'\n')
select=set(e['caller'] for e in edges if e['target'].startswith('lift_terminal') or e['caller'].startswith('lift_terminal') or e['caller'].startswith('__wrap_'));select.update(['exit','abort','main','__libnx_exception_handler','__wrap_abort'])
with (O/'terminal-calls.dis').open('w') as f:subprocess.run(['/usr/bin/llvm-objdump-19','-d','--disassemble-symbols='+','.join(sorted(select)),str(ELF)],stdout=f,check=True)
print('PASS strong GPU provider, CRT GOT exit wrapper, instrumented exits, durable sink; edges',len(edges),'GPU callers',len(gpu))
