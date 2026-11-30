from pathlib import Path
import argparse,subprocess,json,hashlib,shutil,sys
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source';P=R/'tests/t1192'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--ubsan',action='store_true');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False)
cmds=[]
def run(c):
 cmds.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
src=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');raw=src.read_text()
run(['python3',str(R/'tests/t1087/emit.py'),'/mnt/v/masseffect/me1-sw2/out/t1190/cfg.json',str(O/'generation'),'--spec',str(R/'tests/t1190/region.json'),'--function','lift_cpp_decode_604110'])
assert (O/'generation/core.cpp').read_bytes()==(S/'lift_cpp_decode.cpp').read_bytes()
sys.path.insert(0,str(R/'tests/t1087'))
from emit import emit
from flag_materialization import policy
plan=json.loads((O/'generation/analysis.json').read_text())
(O/'policy.json').write_text(json.dumps(policy(plan),indent=2))
new=emit(plan,'lift_cpp_decode_flags_604110',dead_flags=True)
(O/'flags.cpp').write_text(new)
variant=(S/'lift_cpp_decode.cpp').read_text().replace('lift_cpp_decode_604110','lift_cpp_decode_eager_604110')+new+'\nextern \"C\" unsigned lift_cpp_decode_flags_enabled;\nextern \"C\" uint64_t lift_cpp_decode_604110(uint64_t*s,unsigned char*c,unsigned char*m){return lift_cpp_decode_flags_enabled?lift_cpp_decode_flags_604110(s,c,m):lift_cpp_decode_eager_604110(s,c,m); }\n'
(O/'variant.cpp').write_text(variant)
adapter=(S/'lift_cpp_core_adapter.S').read_text().replace('lift_cpp_core_guest_entry','lift_cpp_decode_guest_entry').replace('lift_cpp_core_605120','lift_cpp_decode_604110');assert adapter==(S/'lift_cpp_decode_adapter.S').read_text()
gate="""stp x17,x30,[sp,#-16]!
adrp x17,lift_cpp_decode_enabled
ldr w17,[x17,:lo12:lift_cpp_decode_enabled]
cbz w17,L_decode_original
ldr x17,[sp]
bl lift_cpp_decode_guest_entry
ldr x30,[sp,#8]
add sp,sp,#16
ret
L_decode_original:
ldp x17,x30,[sp],#16
"""
anchor='_fn_0x604110:\n';patched=raw.replace(anchor,anchor+gate);assert patched.replace(gate,'')==raw and patched!=raw
(O/'code_125.s').write_text(patched)
base=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs/f_replay.s').read_text();oldentry='L_fn_0x604f60_loc_0x605120';oldend='L_fn_0x604f60_loc_0x6053af'
left=base[:base.index(oldentry+':')];left=left.replace('adrp x2,outptr','mrs x2,tpidr_el0\nadd x2,x2,#:tprel_hi12:lift_host_active_context_v2\nadd x2,x2,#:tprel_lo12_nc:lift_host_active_context_v2\nstr x1,[x2]\nadrp x2,outptr');right=base[base.index(oldend+':'):];right=right.replace('movz x0,#0x53af\nmovk x0,#0x60,lsl #16','ldr x0,[sp,#128]')
left=left.replace('b '+oldentry,'adr x30,'+oldend+'\nb _fn_0x604110').replace('b native_entry','adr x30,'+oldend+'\nb _fn_0x604110_candidate');left=left[:left.index('native_entry:')]
body=raw[raw.index(anchor):raw.index('.globl _fn_0x6042a0',raw.index(anchor))]
# Trace guest writes with the same full-save frame used by the production adapter.
save=adapter[adapter.index('sub sp,sp,#768'):adapter.index('bl _recomp_guest_context_v2')]
restore=adapter[adapter.index('ldp q0,q1'):adapter.rindex('ret')]
import re
def trace(m):
 inst=m[0];reg=m[1];num=int(m[2]);address=m[3]
 ad=['ldr x0,[sp,#'+('208' if address=='x26' else '128')+']'] if address in ['x26','x16'] else ['ldr x0,[sp,#56]','sub x0,x0,x28']
 width=16 if reg=='q' else 8 if reg=='x' else 4
 events=[]
 for k in range(2 if width==16 else 1):
  off=(256+num*16+k*8) if reg=='q' else num*8
  events+= [save,*ad,*(['add x0,x0,#8'] if k else []),'mov w1,#'+str(8 if width==16 else width),'ldr x2,[sp,#'+str(off)+']','bl trace_arm_write',restore]
 return '\n'.join(events)+'\n'+inst
pat=r'(?:str|stlr) ([xwq])(\d+), \[(?:x28, (x16|x26)|(x7))\]'
# Normalize capture group for the direct host pointer.
def wrap(m):
 class Match:
  def __getitem__(self,k):return m[0] if k==0 else (m[3] or m[4]) if k==3 else m[k]
 return trace(Match())
verified=re.sub(pat,wrap,body)
assert verified.count('bl trace_arm_write')==18,verified.count('bl trace_arm_write')
dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';flags=['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O3','-fno-exceptions','-fno-rtti','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(S),'-Dlift_cpp_access_mode=lift_cpp_decode_access_mode','-Dlift_cpp_rcpc_available=lift_cpp_decode_rcpc_available']
if a.ubsan:flags+=['-fsanitize=undefined','-fsanitize-undefined-trap-on-error']
objects=[]
for v,asm in [('f',body),('v',verified),('p',body)]:
 replay=left+'_fn_0x604110_candidate:\n'+gate+asm+right
 replay=replay.replace('t1111_f_','t1111_'+v+'_')
 (O/(v+'_replay.s')).write_text(replay)
 run([dk+'as','-march=armv8.4-a',str(O/(v+'_replay.s')),'-o',str(O/(v+'_replay.o'))]);objects.append(O/(v+'_replay.o'))
 adap=adapter.replace('lift_cpp_decode_guest_entry','t1111_'+v+'_guest_entry').replace('lift_cpp_decode_604110','t1190_'+v+'_cpp_decode')
 (O/(v+'_adapter.s')).write_text(adap)
 # Gate symbol resolves to its own adapter in each replay object.
 run([dk+'objcopy','--redefine-sym','lift_cpp_decode_guest_entry=t1111_'+v+'_guest_entry',str(O/(v+'_replay.o'))])
 run([dk+'as','-march=armv8.4-a',str(O/(v+'_adapter.s')),'-o',str(O/(v+'_adapter.o'))]);objects.append(O/(v+'_adapter.o'))
 defs=['-Dlift_cpp_decode_604110=t1190_'+v+'_cpp_decode','-Dlift_cpp_decode_eager_604110=t1192_'+v+'_eager','-Dlift_cpp_decode_flags_604110=t1192_'+v+'_flags']+(['-DT1087_COVERAGE'] if v=='v' else [])
 run([dk+'g++',*flags,*defs,'-c',str(S/'lift_cpp_decode.cpp') if v=='p' else str(O/'variant.cpp'),'-o',str(O/(v+'_core.o'))]);objects.append(O/(v+'_core.o'))
# Exact production objects for the archive,also linked into the f replay via symbol-only objcopy.
D=O/'switch';D.mkdir()
for name,source,compiler in [('decode',O/'variant.cpp','g++'),('adapter',S/'lift_cpp_decode_adapter.S','gcc'),('select',P/'select.c','gcc'),('code_125',O/'code_125.s','gcc')]:
 extra=flags if compiler=='g++' else ['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O2']
 run([dk+compiler,*extra,'-c',str(source),'-o',str(D/(name+'.o'))])
run([dk+'ar','rcsD',str(D/'libt1192_cpp.a'),*[str(D/(n+'.o'))for n in ['decode','adapter','select']]])
if not a.ubsan:
 run([dk+'objcopy','--redefine-sym','lift_cpp_decode_604110=t1190_f_cpp_decode','--redefine-sym','lift_cpp_decode_eager_604110=t1192_f_eager','--redefine-sym','lift_cpp_decode_flags_604110=t1192_f_flags',str(D/'decode.o'),str(O/'f_core.o')])
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2']
run([*cc,'-c',str(R/'runtime/bare/guest_context.S'),'-o',str(O/'context.o')]);objects.append(O/'context.o')
run([*cc,str(P/'probe.cpp'),*map(str,objects),'-o',str(O/'replay.elf')])
(O/'build.json').write_text(json.dumps(dict(commands=cmds,ubsan_trap=a.ubsan,exact_production_core=not a.ubsan,source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),producer_sources={str(f.relative_to(R)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [P/'build.py',P/'probe.cpp',R/'tests/t1190/region.json',R/'tests/t1087/emit.py',R/'tests/t1087/region.py',R/'tests/t1087/flag_materialization.py',P/'select.c',R/'runtime/bare/guest_context.S',S/'lift_cpp_decode.cpp',S/'lift_cpp_decode_adapter.S',S/'lift_cpp_decode_select.c',S/'lift_cpp_core_model.h',S/'lift_cpp_ordered_access.h']},artifacts={str(f.relative_to(O)):hashlib.sha256(f.read_bytes()).hexdigest()for f in O.rglob('*')if f.is_file()}),indent=2))
print('BUILD PASS',O)
