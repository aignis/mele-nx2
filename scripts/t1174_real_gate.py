from pathlib import Path
import subprocess,json,hashlib,re,struct,os,shutil
from t1174_real_elf import Elf,branch,adrp,sx
R=Path(__file__).resolve().parents[1];O=R/'out/t1174-real-gate';O.mkdir(parents=True,exist_ok=False)
P=Path('/mnt/v/masseffect/me1-sw2/out/t1174/34ed75a7');D=Path('/mnt/v/masseffect/me1-sw2/out/t1174-compose');F=D/'102-cpp-batch2-ME1.elf'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
frozen={str(p):h(p) for p in D.rglob('*') if p.is_file()}
sealed=json.loads((D/'payload-receipt.json').read_text());obj=P/'switch/code_125.o';lib=P/'switch/libt1122_cpp.a'
assert h(obj)==next(x['sha256'] for x in sealed['corpus'] if x['effective'].endswith('/code_125.o'))
assert h(lib)==sealed['archives'][str(lib)]['sha256']
t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2']
commands=[]
def run(c,n,env=None):
 commands.append(c)
 with (O/n).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True,timeout=240,env=os.environ|(env or {}))
e=Elf(obj);final=Elf(F);rows=[]
for region,entry,end,original,helper in [('core','605120','6053af','L_t1122_original','lift_cpp_core'),('prefix','604f7c','604f9e','L_t1174_prefix_original','lift_cpp_prefix')]:
 W=O/region;W.mkdir();label='L_fn_0x604f60_loc_';start=label+'0x'+entry;stop=label+'0x'+end;gate=e.sy[start]-36
 assert e.word(gate)==0xa9bf7bf0
 sec=next(idx for name,idx,val,size in e.symbols if name==start)
 cmd=[t+'objcopy']
 for name in [start,stop,original]:cmd+=['--globalize-symbol',name]
 cmd+=['--add-symbol','test_gate='+e.names[sec]+':'+hex(gate)+',global',str(obj),str(W/'corpus.o')];run(cmd,region+'-export.log')
 assert Elf(W/'corpus.o').at(0,e.ss[sec][5])==e.at(0,e.ss[sec][5])
 a=(P/('inputs/f_replay.s' if region=='core' else 'evidence/prefix/f_replay.s')).read_text()
 left=a[:a.index('native_entry:')].replace('b native_entry','b test_gate').replace('b '+start,'b test_gate')
 right=a[a.index(stop+':'):].replace(stop+':','.global test_exit\ntest_exit:')
 (W/'wrapper.s').write_text(left+right+'\n.global _recomp_guest_context_v2\n.set _recomp_guest_context_v2,t1111_f_context\n')
 run([t+'as','-march=armv8.4-a',str(W/'wrapper.s'),'-o',str(W/'wrapper.o')],region+'-wrapper.log')
 common="""
#include <sys/auxv.h>
#include <asm/hwcap.h>
extern "C" {unsigned lift_cpp_core_enabled, lift_cpp_prefix_enabled, lift_cpp_access_mode;extern const unsigned lift_cpp_rcpc_available=(getauxval(AT_HWCAP)&HWCAP_LRCPC)&&!getenv("T1134_DISABLE_RCPC");}
static unsigned selected_core,selected_prefix;
static void configure(){lift_cpp_access_mode=atoi(getenv("MODE"));selected_core=atoi(getenv("CORE"));selected_prefix=atoi(getenv("PREFIX"));lift_cpp_core_enabled=selected_core;lift_cpp_prefix_enabled=selected_prefix;}
static void reference(uint64_t*s,unsigned char*c){lift_cpp_core_enabled=lift_cpp_prefix_enabled=0;t1111_f_arm_core(s,c);lift_cpp_core_enabled=selected_core;lift_cpp_prefix_enabled=selected_prefix;}
"""
 if region=='prefix':
  p=(P/'sources/tests/t1174/prefix_replay.cpp').read_text().replace('unsigned lift_cpp_access_mode;','').replace('unsigned lift_cpp_prefix_enabled=1;','')
  p=re.sub(r'extern const unsigned lift_cpp_rcpc_available=.*?;','',p)
  pos=p.index('uint64_t coverage');p=p[:pos]+common+p[pos:]
  i=p.index('  t1111_v_arm_core(a,ca);');j=p.index('  // The exact uninstrumented',i);p=p[:i]+p[j:]
  p=p.replace('t1111_f_arm_core(a,ca);','reference(a,ca);')
  i=p.index(' for(unsigned i=0;i<11;');j=p.index(' printf("GATE',i);p=p[:i]+p[j:]
  p=p.replace(' auto*ma=arena();',' configure();auto*ma=arena();')
  p=p.replace('ordered_writes=4096','final_write_bytes=all').replace('instructions=11/11','region_instructions=unaltered')
  (W/'probe.cpp').write_text(p);sources=[str(W/'probe.cpp')]
 else:
  B=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');p=(B/'sources/probe.cpp').read_text();pos=p.index('uint64_t t1111_v_coverage');p=p[:pos]+common+p[pos:]
  p=p.replace('t1111_v_arm_core(sa,ca);','reference(sa,ca);').replace('t1111_v_cpp_arm_core(sb,cb);','t1111_f_cpp_arm_core(sb,cb);').replace('t1111_v_last_rip','t1111_f_last_rip')
  p=p.replace('    if(arm_count!=cpp_count||memcmp(arm_writes,cpp_writes,arm_count*sizeof(Write))){fail("ordered_writes",id,mutation);return false;}','')
  p=p.replace('||!save_trace(id,0,arm_writes,arm_count)||!save_trace(id,1,cpp_writes,cpp_count)','')
  p=p.replace('ordered_writes=PASS','final_captured_bytes=PASS')
  pos=p.index('    unsigned covered=0;');p=p[:pos]+'    log_line("PASS real=%u mutations=%u state_flags_context_and_captured_write_ranges=PASS\\n",real_pass,mutation_pass);fclose(journal);return 0;\n}\n'
  p=p.replace('all consumed fields and strict binary output roundtrip checked','consumed fields and final captured bytes checked; write order NOT observed')
  p=p.replace('    out_root=output_root;','    configure();out_root=output_root;')
  (W/'probe.cpp').write_text(p);shutil.copyfile(B/'fixtures.hpp',W/'fixtures.hpp');sources=[str(W/'probe.cpp'),str(B/'sources/main.cpp'),'-I'+str(B/'sources'),'-I'+str(W)]
 run([*cc,*sources,str(W/'wrapper.o'),str(W/'corpus.o'),str(lib),'-Wl,--unresolved-symbols=ignore-all','-Wl,--no-relax','-o',str(W/'gate.elf')],region+'-link.log')
 test=Elf(W/'gate.elf');b=bytearray(test.b);at=test.sy[stop];target=test.sy['test_exit'];assert abs(target-at)<(1<<27)
 section=next(s for s in test.ss if s[3]<=at<s[3]+s[5] and s[1]!=8);off=section[4]+at-section[3];before=b[off:off+4].hex();struct.pack_into('<I',b,off,0x14000000|(((target-at)//4)&0x3ffffff));(W/'gate.elf').write_bytes(b)
 reloc=set()
 for s in e.ss:
  if s[1]==4 and s[7]==sec:
   for off in range(s[4],s[4]+s[5],24):reloc.add(struct.unpack_from('<Q',e.b,off)[0])
 size=e.sy[stop]-gate;gx=test.sy['test_gate'];gf=final.sy[start]-36;masks=[i for i in range(0,size,4) if gate+i in reloc]
 for i in range(0,size,4):
  if i not in masks:assert test.word(gx+i)==final.word(gf+i),(region,hex(i))
 paths=[]
 for image,g in [(test,gx),(final,gf)]:
  assert image.word(g)==0xa9bf7bf0
  selector=adrp(image,g+4)+((image.word(g+8)>>10)&4095)*4;assert selector==image.sy[helper+'_enabled']
  assert g+12+(sx((image.word(g+12)>>5)&0x7ffff,19)<<2)==image.sy[original]
  assert branch(image,g+20)==image.sy[helper+'_guest_entry']
  assert branch(image,g+28)==image.sy[stop]
  ad=image.sy[helper+'_guest_entry'];core=image.sy[helper+('_605120' if region=='core' else '_604f7c')]
  calls=[a for a in range(ad,ad+400,4) if image.word(a)>>26==0x25 and branch(image,a)==core];assert calls
  paths.append(dict(gate=hex(g),selector=hex(selector),adapter=hex(ad),cpp=hex(core),core_BL=[hex(a) for a in calls],original=hex(image.sy[original]),continuation=hex(image.sy[stop])))
 runs=[]
 for mode,rcpc in [(0,1),(1,1),(2,1),(2,0)]:
  for core_on in [0,1]:
   for prefix_on in [0,1]:
    name=f'{region}-{mode}-{rcpc}-{core_on}-{prefix_on}';env=dict(MODE=str(mode),CORE=str(core_on),PREFIX=str(prefix_on))
    if not rcpc:env['T1134_DISABLE_RCPC']='1'
    log=O/(name+'.trace');cmd=['qemu-aarch64-static','-cpu','max','-d','in_asm','-D',str(log),str(W/'gate.elf')]
    if region=='prefix':cmd+=['0']
    else:cmd += ['/home/icasula/e1-t1174-cpp-batches/out/t1174-batch02-switch02/romfs/t1111',str(W/name),'0']
    run(cmd,name+'.log',env);trace=log.read_text();seen=lambda a:bool(re.search(r'0x0*'+format(a,'x')+':',trace))
    chosen=core_on if region=='core' else prefix_on
    assert seen(gx) and seen(test.sy['test_exit'])
    # Reference executes OFF in every run; ON must additionally reach the adapter/core.
    assert seen(test.sy[helper+'_guest_entry'])==bool(chosen)
    assert seen(test.sy[helper+('_605120' if region=='core' else '_604f7c')])==bool(chosen)
    assert seen(test.sy[original])
    runs.append(dict(mode=mode,rcpc=rcpc,core=core_on,prefix=prefix_on,selected=chosen,status='PASS',trace_sha256=h(log),log=(O/(name+'.log')).name))
 rows.append(dict(region=region,bytes_compared=size,relocated_word_offsets=masks,DMB=sum(e.word(gate+i)&0xfffff0ff==0xd50330bf for i in range(0,size,4)),paths=dict(test=paths[0],final=paths[1]),exit_patch=dict(address=hex(at),original=before,branch_to=hex(target)),runs=runs))
assert frozen=={str(p):h(p) for p in D.rglob('*') if p.is_file()}
(O/'result.json').write_text(json.dumps(dict(status='PASS',frozen_artifacts=frozen,object_sha256=h(obj),archive_sha256=h(lib),commands=commands,regions=rows,limitations='Linux ABI wrapper/context provider, gates entered at internal region boundaries, two continuation instructions replaced in isolated Linux test ELFs only. Other corpus imports unresolved and unexecuted. Full guest function and Horizon not executed; write comparison covers final bytes, not temporal order or multicore memory model. Selectors frozen by harness; Switch parser/boot not re-executed. No performance claim.'),indent=2))
print('PASS corpus gates core/prefix, 32 combinations; frozen artifacts intact')
