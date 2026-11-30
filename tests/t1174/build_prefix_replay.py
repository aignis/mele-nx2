from pathlib import Path
import argparse,json,hashlib,subprocess,re,sys,shutil
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tests/t1087'));from region import analyze
p=argparse.ArgumentParser();p.add_argument('--switch',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--ubsan',action='store_true');a=p.parse_args();O=a.out.resolve();O.mkdir(parents=True,exist_ok=False);S=R/'runtime/switch/source';P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';commands=[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipt=json.loads((P/'receipt.json').read_text());assert sha(P/'f_replay.s')==receipt['artifacts']['f_replay.s']
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');cfg=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json').read_text());spec=json.loads((R/'tests/t1174/regions/prefix_604f7c.json').read_text());plan=analyze(cfg,spec,source,Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c'));raw=source.read_text()
def boundary(pc):
 label='L_fn_0x604f60_loc_'+hex(pc)+':'
 if label in raw:return raw.index(label)
 return raw.index('    // '+hex(pc)+':')
body=raw[boundary(spec['entry']):boundary(spec['end'])]
entry='L_fn_0x604f60_loc_0x604f7c';end='L_fn_0x604f60_loc_0x604f9e'
if not body.startswith(entry+':'):body=entry+':\n'+body
base=(P/'f_replay.s').read_text();oldentry='L_fn_0x604f60_loc_0x605120';oldend='L_fn_0x604f60_loc_0x6053af';left=base[:base.index(oldentry+':')];right=base[base.index(oldend+':'):]
right=right.replace('movz x0,#0x53af\nmovk x0,#0x60,lsl #16','movz x0,#'+hex(spec['end']&65535)+'\nmovk x0,#'+hex((spec['end']>>16)&65535)+',lsl #16')
replay=(left+body.replace('_recomp_guest_context_v2','t1111_f_context')+right).replace(oldentry,entry).replace(oldend,end)
# Execute the exact selector gate taken from the full production corpus object.
production=(a.switch.resolve()/'code_125.s').read_text();pe=production.index(entry+':');pg=production[production.rfind('stp x16,x30,[sp,#-16]!',0,pe):pe];assert 'lift_cpp_prefix_enabled' in pg and 'lift_cpp_prefix_guest_entry' in pg
old_native='native_entry:\nbl t1111_f_guest_entry\nb '+end;assert old_native in replay
replay=replay.replace(old_native,'native_entry:\n'+pg.replace('lift_cpp_prefix_guest_entry','t1111_f_guest_entry')+'b '+entry)
# The pinned replay wrapper and production bridge are reused; no new ABI emitter.
# Instrument only reference guest stores with the established full-save frame.
save=['sub sp,sp,#768']+[f'stp x{i},x{i+1},[sp,#{i*8}]' for i in range(0,30,2)]+['str x30,[sp,#240]','mrs x9,nzcv','str x9,[sp,#248]']+[f'stp q{i},q{i+1},[sp,#{256+i*16}]' for i in range(0,32,2)]
restore=[f'ldp q{i},q{i+1},[sp,#{256+i*16}]' for i in range(0,32,2)]+['ldr x9,[sp,#248]','msr nzcv,x9','ldr x30,[sp,#240]']+[f'ldp x{i},x{i+1},[sp,#{i*8}]' for i in range(0,30,2)]+['add sp,sp,#768']
def instrument(m):
 inst=m[0];width=2 if 'h ' in inst else 4;reg=int(m[1] or m[2]);direct='x28' in inst
 address=['ldr x0,[sp,#128]'] if direct else ['ldr x0,[sp,#56]','sub x0,x0,x28']
 return '\n'.join(save+address+[f'mov w1,#{width}',f'ldr x2,[sp,#{reg*8}]','bl trace_arm_write']+restore)+'\n'+inst
verified=re.sub(r'(?:strh? w(\d+), \[x28, x16\]|stlrh? w(\d+), \[x7\])',instrument,replay).replace('t1111_f_','t1111_v_')
assert verified.count('bl trace_arm_write')==2
(O/'f_replay.s').write_text(replay);(O/'v_replay.s').write_text(verified)
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,stdout=f,stderr=subprocess.STDOUT,check=True)
objects=[]
for v in ['f','v']:
 run([sdk+'as','-march=armv8.4-a',str(O/(v+'_replay.s')),'-o',str(O/(v+'_replay.o'))]);objects.append(O/(v+'_replay.o'))
 run([sdk+'objcopy','--redefine-sym','lift_cpp_prefix_guest_entry=t1111_'+v+'_guest_entry','--redefine-sym','_recomp_guest_context_v2=t1111_'+v+'_context',*(['--redefine-sym','lift_cpp_prefix_604f7c=t1174_v_cpp_prefix'] if v=='v' else []),str(a.switch.resolve()/'switch/prefix_adapter.o'),str(O/(v+'_adapter.o'))]);objects.append(O/(v+'_adapter.o'))
 flags=['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O3','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(S)]
 if v=='v' or a.ubsan:
  if a.ubsan:flags+=['-fsanitize=undefined','-fsanitize-undefined-trap-on-error']
  if v=='v':flags+=['-DT1087_COVERAGE','-Dlift_cpp_prefix_604f7c=t1174_v_cpp_prefix']
  run([sdk+'g++',*flags,'-c',str(S/'lift_cpp_prefix.cpp'),'-o',str(O/(v+'_core.o'))])
 else:shutil.copyfile(a.switch.resolve()/'switch/prefix_core.o',O/'f_core.o')
 objects.append(O/(v+'_core.o'))
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-O2','-static','-I'+str(S)]
run(cc+[str(R/'tests/t1174/prefix_replay.cpp'),*map(str,objects),'-o',str(O/'prefix-replay.elf')])
run(cc+['-pthread','-DT1174_PUBLICATION',str(R/'tests/t1174/prefix_replay.cpp'),*map(str,objects),'-o',str(O/'prefix-publication.elf')])
(O/'analysis.json').write_text(json.dumps(plan,indent=2)+'\n');(O/'build.json').write_text(json.dumps(dict(commands=commands,ubsan_trap=a.ubsan,elf_sha256=sha(O/'prefix-replay.elf'),production_core_sha256=sha(a.switch.resolve()/'switch/prefix_core.o'),reference_source_sha256=sha(source),reference_adapter_sha256=sha(S/'lift_cpp_core_adapter.S'),exact_production_core_used=not a.ubsan,bridge='Symbol substitutions only on actual production prefix adapter;same768-byte register/SIMD/NZCV frame.'),indent=2)+'\n');print('PREFIX REPLAY BUILD PASS',O)
