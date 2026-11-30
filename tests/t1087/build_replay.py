from pathlib import Path
import json,subprocess,shutil,sys,re
R=Path(__file__).resolve().parents[2];O=R/'out/replay';O.mkdir(exist_ok=True)
subprocess.run(['python3',str(R/'tests/t1087/emit.py'),'/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json',str(O)],check=True)
shutil.copyfile(R/'tests/t1087/model.h',O/'model.h')
# Updated emitter defaults to the validated scalar memory model,not memcpy.
for header in ['lift_cpp_core_model.h','lift_cpp_ordered_access.h']:shutil.copyfile(R/'runtime/switch/source'/header,O/header)
with (O/'core.cpp').open('a') as f:f.write('\nextern \"C\" { unsigned lift_cpp_access_mode=0; extern const unsigned lift_cpp_rcpc_available=0; }\n')
s=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s').read_text();a=s.index('L_fn_0x604f60_loc_0x605120:');b=s.index('L_fn_0x604f60_loc_0x6053af:',a);core=s[a:b]
save=['sub sp,sp,#768']+[f'stp x{i},x{i+1},[sp,#{i*8}]' for i in range(0,30,2)]+['str x30,[sp,#240]','mrs x9,nzcv','str x9,[sp,#248]']+[f'stp q{i},q{i+1},[sp,#{256+i*16}]' for i in range(0,32,2)]
restore=[f'ldp q{i},q{i+1},[sp,#{256+i*16}]' for i in range(0,32,2)]+['ldr x9,[sp,#248]','msr nzcv,x9','ldr x30,[sp,#240]']+[f'ldp x{i},x{i+1},[sp,#{i*8}]' for i in range(0,30,2)]+['add sp,sp,#768']
adapter=['.text','.arch armv8.4-a','.global t1087_cpp_guest_entry','t1087_cpp_guest_entry:']+save+['bl _recomp_guest_context_v2','mov x1,x16','mov x0,sp','mov x2,x28','bl cpp_core']+restore+['ret']
if len(sys.argv)>1 and sys.argv[1]=='coverage':
 def instrument(m):
  inst=m[0];width=2 if 'h ' in inst else 4;reg=int(m[1] or m[2]);direct='x28' in inst
  address=['ldr x0,[sp,#128]'] if direct else ['ldr x0,[sp,#56]','sub x0,x0,x28']
  hook=save+address+[f'mov w1,#{width}',f'ldr x2,[sp,#{reg*8}]','bl trace_arm_write']+restore
  return '\n'.join(hook)+'\n'+inst
 core=re.sub(r'(?:strh? w(\d+), \[x28, x16\]|stlrh? w(\d+), \[x7\])',instrument,core)
(O/'adapter.s').write_text('\n'.join(adapter)+'\n')
# Replay adapter retains caller ABI and the two implementations share the same transitions.
lines=['.data','.balign 16','outptr: .quad 0','ctxptr: .quad 0','.text','.arch armv8.4-a']
for name,target in [('arm_core','L_fn_0x604f60_loc_0x605120'),('cpp_arm_core','native_entry')]:
 lines+=['.global '+name,name+':','sub sp,sp,#160']+[f'stp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(19,31,2)]+[f'stp d{i},d{i+1},[sp,#{96+(i-8)*8}]' for i in range(8,16,2)]+['adrp x2,outptr','str x0,[x2,:lo12:outptr]','adrp x2,ctxptr','str x1,[x2,:lo12:ctxptr]','mov x17,x0','ldr x16,[x17,#248]','msr nzcv,x16']+[f'ldp q{i},q{i+1},[x17,#{256+i*16}]' for i in range(0,32,2)]+[f'ldp x{i},x{i+1},[x17,#{i*8}]' for i in range(0,16,2)]+[f'ldp x{i},x{i+1},[x17,#{i*8}]' for i in range(18,30,2)]+['ldr x16,[x17,#128]','b '+target]
lines+=['native_entry:','bl t1087_cpp_guest_entry','b L_fn_0x604f60_loc_0x6053af',core,'L_fn_0x604f60_loc_0x6053af:']+save+['adrp x17,outptr','ldr x17,[x17,:lo12:outptr]']
for i in range(0,768,8):lines+= [f'ldr x0,[sp,#{i}]',f'str x0,[x17,#{i}]']
lines+=['add sp,sp,#768']+[f'ldp d{i},d{i+1},[sp,#{96+(i-8)*8}]' for i in range(8,16,2)]+[f'ldp x{i},x{i+1},[sp,#{(i-19)*8}]' for i in range(19,31,2)]+['add sp,sp,#160','ret','.global _recomp_guest_context_v2','_recomp_guest_context_v2:','adrp x16,ctxptr','ldr x16,[x16,:lo12:ctxptr]','ret']
(O/'replay.s').write_text('\n'.join(lines)+'\n')
cmd=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdlib++','-nostdinc++','-fno-exceptions','-fno-rtti','-static','-O3','-g','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(O),str(O/'core.cpp'),str(R/'tests/t1087/replay.cpp'),str(O/'adapter.s'),str(O/'replay.s'),'-o',str(O/'replay')]
if len(sys.argv)>1 and sys.argv[1]=='coverage':cmd.insert(1,'-DT1087_COVERAGE');cmd[-1]+='-coverage'
subprocess.run(cmd,check=True)
(O/'build.json').write_text(json.dumps(dict(command=cmd),indent=2))
