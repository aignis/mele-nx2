# Build production hook and replay exact Switch objects.
from pathlib import Path
import argparse,hashlib,json,subprocess,shutil
R=Path(__file__).resolve().parents[2];S=R/'runtime/switch/source'
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();O=Path(a.output).resolve();O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
subprocess.run(['python3',str(R/'tests/t1174/generate_batch.py'),'--out',str(O/'generation')],check=True)
P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs')
receipt=json.loads((P/'receipt.json').read_text())
source_inputs={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in S.glob('lift_cpp*') if p.is_file()}
for n in ['core.cpp','model.h','f_adapter.s','f_replay.s','v_adapter.s','v_replay.s','data-manifest.json','fixtures.hpp']:
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==receipt['artifacts'][n],n
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s')
manifest=json.loads((P/'data-manifest.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['source_sha256']
entry='L_fn_0x604f60_loc_0x605120:';end='L_fn_0x604f60_loc_0x6053af'
def gate(adapter,skip):
 return '\n'.join(['stp x16,x30,[sp,#-16]!','adrp x16,lift_cpp_core_enabled','ldr w16,[x16,:lo12:lift_cpp_core_enabled]','cbz w16,'+skip,'ldr x16,[sp]','bl '+adapter,'ldp x16,x30,[sp],#16','b '+end,skip+':','ldp x16,x30,[sp],#16'])+'\n'
s=source.read_text();assert s.count(entry)==1
patched=s.replace(entry,gate('lift_cpp_core_guest_entry','L_t1122_original')+entry)
(O/'code_125.s').write_text(patched)
prefix_entry='L_fn_0x604f60_loc_0x604f7c:';prefix_end='L_fn_0x604f60_loc_0x604f9e'
prefix_gate=gate('lift_cpp_prefix_guest_entry','L_t1174_prefix_original').replace(end,prefix_end).replace('lift_cpp_core_enabled','lift_cpp_prefix_enabled')
assert patched.count(prefix_entry)==1
patched=patched.replace(prefix_entry,prefix_gate+prefix_entry)
assert prefix_end+':' not in s
patched=patched.replace('    // 0x604f9e:',prefix_end+':\n    // 0x604f9e:',1)
(O/'code_125.s').write_text(patched)
assert patched.replace(gate('lift_cpp_core_guest_entry','L_t1122_original'),'').replace(prefix_gate,'').replace(prefix_end+':\n','')==s
for n in ['fixtures.hpp','data-manifest.json']:shutil.copyfile(P/n,O/n)
shutil.copytree(P/'romfs',O/'romfs')
D=O/'switch';D.mkdir();dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
commands=[]
def run(cmd):
 commands.append(cmd)
 with (O/'build.log').open('a') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
flags=['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O3','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(S)]
run([dk+'g++']+flags+['-c',str(S/'lift_cpp_core.cpp'),'-o',str(D/'f_core.o')])
run([dk+'gcc','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O2','-D__SWITCH__','-isystem','/opt/devkitpro/libounce/include','-Wall','-Wextra','-Werror','-c',str(S/'lift_cpp_core_select.c'),'-o',str(D/'select.o')])
run([dk+'as','-march=armv8.4-a',str(S/'lift_cpp_core_adapter.S'),'-o',str(D/'f_adapter.o')])
run([dk+'g++']+flags+['-c',str(S/'lift_cpp_prefix.cpp'),'-o',str(D/'prefix_core.o')])
run([dk+'as','-march=armv8.4-a',str(S/'lift_cpp_prefix_adapter.S'),'-o',str(D/'prefix_adapter.o')])
run([dk+'as','-march=armv8.4-a',str(O/'code_125.s'),'-o',str(D/'code_125.o')])
run([dk+'ar','rcsD',str(D/'libt1122_cpp.a')]+[str(D/n) for n in ['f_core.o','f_adapter.o','select.o','prefix_core.o','prefix_adapter.o']])
for v in ['v','f']:
 replay=(P/(v+'_replay.s')).read_text()
 old='native_entry:\nbl t1111_'+v+'_guest_entry\nb '+end
 assert replay.count(old)==1
 replay=replay.replace(old,'native_entry:\n'+gate('lift_cpp_core_guest_entry' if v=='f' else 't1111_v_guest_entry','L_t1122_'+v+'_original')+'b '+entry[:-1])
 if v=='f':replay=replay.replace('t1111_f_context','_recomp_guest_context_v2')
 (O/(v+'_replay.s')).write_text(replay)
 run([dk+'as','-march=armv8.4-a',str(O/(v+'_replay.s')),'-o',str(D/(v+'_replay.o'))])
 if v=='v':
  adapter=(S/'lift_cpp_core_adapter.S').read_text().replace('lift_cpp_core_guest_entry','t1111_v_guest_entry').replace('_recomp_guest_context_v2','t1111_v_context').replace('lift_cpp_core_605120','t1111_v_cpp_core')
  (O/'v_adapter.s').write_text(adapter);run([dk+'as','-march=armv8.4-a',str(O/'v_adapter.s'),'-o',str(D/'v_adapter.o')])
  run([dk+'g++']+flags+['-DT1087_COVERAGE','-Dlift_cpp_core_605120=t1111_v_cpp_core','-Dcoverage=t1111_v_coverage','-Dcheck_read=t1111_check_read','-Dcheck_write=t1111_check_write','-Dtrace_cpp_write=t1111_trace_cpp_write','-c',str(S/'lift_cpp_core.cpp'),'-o',str(D/'v_core.o')])
probe=(R/'tests/t1111/probe.cpp').read_text()
probe=probe.replace('static bool verify(', 'extern "C" { unsigned lift_cpp_core_enabled=1; unsigned lift_cpp_access_mode=1;extern const unsigned lift_cpp_rcpc_available=0; }\nstatic bool verify(')
needle='    arm_count=cpp_count=0;t1111_v_last_rip=0;'
probe=probe.replace(needle,'''    uint64_t initial[96];unsigned char initial_ctx[160],initial_mem[7][8192];
    memcpy(initial,sb,768);memcpy(initial_ctx,cb,160);
    for(unsigned k=0;k<7;k++)memcpy(initial_mem[k],arena_b+x.ranges[k].address,x.ranges[k].size);
'''+needle)
needle='    if(mutation<0){\n        if(!same_state(sa,ca,y.state,y.context))return false;'
assert needle in probe
probe=probe.replace(needle,'''    for(unsigned access=0;access<3;access++)for(unsigned mode=0;mode<2;mode++){
        lift_cpp_access_mode=access;
        lift_cpp_core_enabled=mode;memcpy(sb,initial,768);memcpy(cb,initial_ctx,160);
        for(unsigned k=0;k<7;k++)memcpy(arena_b+x.ranges[k].address,initial_mem[k],x.ranges[k].size);
        t1111_f_cpp_arm_core(sb,cb);
        if(!same_state(sa,ca,sb,cb))return false;
        for(auto &r:x.ranges)if(memcmp(arena_a+r.address,arena_b+r.address,r.size)){fail("production_gate_memory");return false;}
    }
    lift_cpp_core_enabled=1;lift_cpp_access_mode=1;
'''+needle)
(O/'probe.cpp').write_text(probe)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++']
linux=[]
for n,src in [('probe',O/'probe.cpp'),('main',R/'tests/t1111/main.cpp')]:
 obj=O/(n+'.o');run(cc+['-O2','-I'+str(O),'-I'+str(R/'tests/t1111'),'-DT1111_SOURCE_ID="T1174-production-adapter"','-c',str(src),'-o',str(obj)]);linux.append(obj)
objects=linux+[D/(v+'_'+n+'.o') for v in ['v','f'] for n in ['core','adapter','replay']]
run(cc+['-static']+[str(x) for x in objects]+['-o',str(O/'replay.elf')])
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h for p,h in source_inputs.items())
result=dict(source_inputs=source_inputs,parent=receipt['commit'],source_sha256=manifest['source_sha256'],commands=commands,production_objects={n:hashlib.sha256((D/n).read_bytes()).hexdigest() for n in ['f_core.o','f_adapter.o','select.o','prefix_core.o','prefix_adapter.o','code_125.o','libt1122_cpp.a']},selector='Core arm64/cpp and access dmb/acquire/rcpc independent; both frozen before guest. Horizon rcpc degrades to acquire because capability is unavailable. DMB remains default; exact ARM64 is default.',integration='Replace only code_125.o; link libt1122_cpp.a; recompile runtime_lift.c with boot call. E2 composition only from integration/me1.',limitations='No whole-game performance assertion; pending NRO review and physical 10-minute scene test')
(O/'build.json').write_text(json.dumps(result,indent=2));print('BUILD PASS',O)
