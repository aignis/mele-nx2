# Four-way controlled comparison; no changes to production or NRO composition.
from pathlib import Path
import subprocess,json,hashlib,shutil,sys
R=Path(__file__).resolve().parents[2];O=R/('out/'+(sys.argv[1] if len(sys.argv)>1 else 't1130')); O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');N=Path('/mnt/v/masseffect/me1-sw2/out/t1122/79246b6a')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
receipts=[json.loads((p/'receipt.json').read_text()) for p in [P,N]]
commands=[];inputs={}
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';objects=[]
for variant in ['old','barrier','gate','prod']:
 for name in ['core','adapter','replay']:
  base=N if (name=='core' and variant in ['barrier','prod']) or (name!='core' and variant in ['gate','prod']) else P
  src=base/'switch'/('f_'+name+'.o');idx=0 if base==P else 1
  assert sha(src)==receipts[idx]['artifacts'][str(src.relative_to(base))]
  inputs[str(src)]=sha(src);obj=O/(variant+'_'+name+'.o')
  cmd=[dk+'objcopy']
  if variant=='barrier' and name=='core':cmd+=['--redefine-sym','lift_cpp_core_605120=t1111_f_cpp_core']
  if variant=='gate' and name=='core':cmd+=['--redefine-sym','t1111_f_cpp_core=lift_cpp_core_605120']
  # Each replay has its own resolver/storage; namespacing alters no instructions.
  cmd+=['--prefix-symbols=t1130_'+variant+'_',str(src),str(obj)];run(cmd);objects.append(obj)
  for item,suffix in [(src,'before'),(obj,'after')]:
   run([dk+'objcopy','-O','binary','--only-section=.text*',str(item),str(O/('text-'+suffix))])
  assert (O/'text-before').read_bytes()==(O/'text-after').read_bytes()
for name in ['core','adapter','replay']:
 src=P/'switch'/('v_'+name+'.o');assert sha(src)==receipts[0]['artifacts'][str(src.relative_to(P))];inputs[str(src)]=sha(src);objects.append(src)
for name in ['fixtures.hpp','data-manifest.json']:
 assert sha(P/name)==receipts[0]['artifacts'][name];shutil.copyfile(P/name,O/name)
shutil.copytree(P/'romfs',O/'romfs')
probe=(P/'sources/probe.cpp').read_text();assert sha(P/'sources/probe.cpp')==receipts[0]['artifacts']['sources/probe.cpp']
decls=['extern "C" {']
for v in ['old','barrier','gate','prod']:decls+=['void t1130_'+v+'_t1111_f_cpp_arm_core(uint64_t*,unsigned char*);']
decls+=['void t1130_old_t1111_f_arm_core(uint64_t*,unsigned char*);','unsigned t1130_gate_lift_cpp_core_enabled=1;','unsigned t1130_prod_lift_cpp_core_enabled=1;','}', 'using Core=void(*)(uint64_t*,unsigned char*);', 'static Core paths[]={t1130_old_t1111_f_arm_core,'+','.join('t1130_'+v+'_t1111_f_cpp_arm_core' for v in ['old','barrier','gate','prod'])+'};', 'static const char *names[]={"arm","old","barrier","gate","prod"};']
probe=probe.replace('static bool verify(', '\n'.join(decls)+'\nstatic bool verify(')
needle='    arm_count=cpp_count=0;t1111_v_last_rip=0;'
probe=probe.replace(needle,'''    uint64_t initial[96];unsigned char initial_ctx[160],initial_mem[7][8192];
    memcpy(initial,sb,768);memcpy(initial_ctx,cb,160);
    for(unsigned k=0;k<7;k++)memcpy(initial_mem[k],arena_b+x.ranges[k].address,x.ranges[k].size);
'''+needle)
needle='    if(mutation<0){\n        if(!same_state(sa,ca,y.state,y.context))return false;'
assert needle in probe
probe=probe.replace(needle,'''    for(unsigned variant=1;variant<5;variant++){
        memcpy(sb,initial,768);memcpy(cb,initial_ctx,160);
        for(unsigned k=0;k<7;k++)memcpy(arena_b+x.ranges[k].address,initial_mem[k],x.ranges[k].size);
        paths[variant](sb,cb);
        if(!same_state(sa,ca,sb,cb)){fail(names[variant]);return false;}
        for(auto &r:x.ranges)if(memcmp(arena_a+r.address,arena_b+r.address,r.size)){fail(names[variant]);return false;}
    }
'''+needle)
start=probe.index('    for(unsigned round=0;round<8;round++){');end=probe.index('    begin=now_ns();unsigned cycles=0;',start)
probe=probe[:start]+'''    // Fixed equal warmup; keep every warm and measured round. Rotate path
    // order and reverse alternate rounds. Each path gets identical restored
    // states and calls, no clock subtraction and no verifier within brackets.
    for(unsigned round=0;round<80;round++){
        uint64_t elapsed[5]={},restore_ns=0,wall=now_ns();unsigned calls=0;
        for(unsigned i=0;i<32;i++)for(unsigned rep=0;rep<128;rep++){
            for(unsigned step=0;step<5;step++){
                unsigned v=(round+rep+((round&1)?4-step:step))%5;
                alignas(16) uint64_t state[96];unsigned char ctx[160];
                uint64_t t=now_ns();setup(cases[i].before,arena_b,state,ctx);restore_ns+=now_ns()-t;
                t=now_ns();paths[v](state,ctx);elapsed[v]+=now_ns()-t;
            }
            calls++;
        }
        wall=now_ns()-wall;
        log_line("COMPARE phase=%s round=%u calls_per_path=%u arm_ns=%llu old_ns=%llu barrier_ns=%llu gate_ns=%llu prod_ns=%llu restore_ns=%llu wall_ns=%llu verifier=OFF adapter=INCLUDED subtraction=NONE local_core_only=1\\n",round<64?"warm":"measure",round,calls,(unsigned long long)elapsed[0],(unsigned long long)elapsed[1],(unsigned long long)elapsed[2],(unsigned long long)elapsed[3],(unsigned long long)elapsed[4],(unsigned long long)restore_ns,(unsigned long long)wall);
    }
'''+probe[end:]
(O/'probe.cpp').write_text(probe)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++']
for name,src in [('probe',O/'probe.cpp'),('main',P/'sources/main.cpp')]:
 obj=O/(name+'.o');run(cc+['-O2','-I'+str(O),'-I'+str(P/'sources'),'-DT1111_SOURCE_ID="T1130-four-way"','-c',str(src),'-o',str(obj)]);objects.insert(0,obj)
run(cc+['-static']+[str(x) for x in objects]+['-o',str(O/'compare.elf')])
(O/'build.json').write_text(json.dumps(dict(commands=commands,inputs=inputs,elf_sha256=sha(O/'compare.elf'),text_unchanged_after_namespacing=True,variants={'old':'original core + original adapter/replay','barrier':'production core + original adapter/replay','gate':'original core + production adapter/replay','prod':'production core + production adapter/replay'},protocol='CPU5 affinity (CPU7 rejected before first run), four serial runs, 64 fixed warmup rounds plus 16 measured rounds each, all five paths receive same 4096 calls per round, rotate and reverse order, no debugger, no clock subtraction, complete logs retained'),indent=2));print('BUILD PASS',O)
