from pathlib import Path
import sys,subprocess,hashlib,json,shutil,re
R=Path(__file__).resolve().parents[2];T=R/'tests/t1134';O=R/'out'/sys.argv[1];O.mkdir(parents=True,exist_ok=False)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
P=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs');N=Path('/mnt/v/masseffect/me1-sw2/out/t1122/79246b6a')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();commands=[];inputs={}
receipts={p:json.loads((p/'receipt.json').read_text())['artifacts'] for p in [P,N]}
def checked(p):
 base=P if p.is_relative_to(P) else N;assert sha(p)==receipts[base][str(p.relative_to(base))];inputs[str(p)]=sha(p);return p
def run(c):
 commands.append(c)
 with (O/'build.log').open('a') as f:subprocess.run(c,check=True,stdout=f,stderr=subprocess.STDOUT)
source=checked(N/'sources/runtime/switch/source/lift_cpp_core.cpp').read_text();source=source.replace('#include "lift_cpp_core_model.h"','#include "ordered_model.h"')
sites=[];lines=[];pc=None
cfgpath=Path('/mnt/v/masseffect/me1-sw2/out/t1087/cfg.json');cfg=json.loads(cfgpath.read_text());inputs[str(cfgpath)]=sha(cfgpath);assert cfg['decoder_revision']=='4516e7a6b476ab149c8143f47bee4289a14f9aed' and cfg['code_sha256']=='2ca86d78101d557825bd7436256eedb4bebdf61a611776884cf9553a45e9624f';decoded={i['PC']:i for b in cfg['blocks'] for i in b['Instructions']}
for l in source.splitlines():
 m=re.match(r'L_([0-9a-f]+):;',l)
 if m:pc=int(m[1],16)
 for op in ['rd','wr']:
  if op+'(' in l:
   assert pc is not None;i=decoded[pc];assert i['Op'] not in ['LEA','PREFETCHT0'];sites.append(dict(pc=pc,guest_pc=hex(pc),width=i['MemBytes'],kind=op,text=i['Text'],policy='fixed_DMB' if pc in [0x6051a7,0x6051bf,0x60525d] else 'stack_DMB' if any(a['Kind']=='mem' and a['Base']=='RSP' for a in i['Args']) else 'aligned_RCPC_else_DMB'))
   l=l.replace(op+'(',op+'_site<'+hex(pc)+'>(')
 lines.append(l)
assert len(sites)==23 and sum(s['policy']=='fixed_DMB' for s in sites)==3 and sum(s['policy']=='stack_DMB' for s in sites)==6
(O/'candidate.cpp').write_text('\n'.join(lines)+'\n');(O/'sites.json').write_text(json.dumps(sites,indent=2))
for n in ['fixtures.hpp','data-manifest.json']:shutil.copyfile(checked(P/n),O/n)
shutil.copytree(P/'romfs',O/'romfs')
dk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
flags=['-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-O3','-fno-exceptions','-fno-rtti','-ffunction-sections','-fdata-sections','-Wall','-Wextra','-Werror','-Wno-unused-label','-Wno-unused-but-set-variable','-I'+str(T)]
run([dk+'g++']+flags+['-g','-c',str(O/'candidate.cpp'),'-o',str(O/'candidate-core-raw.o')])
run([dk+'g++']+flags+['-g','-DT1087_COVERAGE','-DT1134_AUDIT_PREFIX="t1134_v_site_"','-Dlift_cpp_core_605120=t1111_v_cpp_core','-Dcoverage=t1111_v_coverage','-Dcheck_read=t1111_check_read','-Dcheck_write=t1111_check_write','-Dtrace_cpp_write=t1111_trace_cpp_write','-c',str(O/'candidate.cpp'),'-o',str(O/'v_core.o')])
objects=[O/'v_core.o']+[checked(P/'switch'/('v_'+n+'.o')) for n in ['adapter','replay']]
for variant in ['current','candidate']:
 for name in ['core','adapter','replay']:
  src=O/'candidate-core-raw.o' if name=='core' and variant=='candidate' else checked(N/'switch'/('f_'+name+'.o'))
  temp=O/(variant+'-'+name+'-prefix.o');obj=O/(variant+'-'+name+'.o')
  run([dk+'objcopy','--prefix-symbols=t1134_'+variant+'_',str(src),str(temp)])
  run([dk+'objcopy','--redefine-sym','t1134_'+variant+'_t1134_rcpc=t1134_rcpc',str(temp),str(obj)]);objects.append(obj)
  for item,suffix in [(src,'before'),(obj,'after')]:run([dk+'objcopy','-O','binary','--only-section=.text*',str(item),str(O/('text-'+suffix))])
  assert (O/'text-before').read_bytes()==(O/'text-after').read_bytes()
probe=checked(P/'sources/probe.cpp').read_text()
declarations="""
#include "platform.h"
extern "C" {
void t1134_current_t1111_f_arm_core(uint64_t*,unsigned char*);
void t1134_current_t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
void t1134_candidate_t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
unsigned t1134_current_lift_cpp_core_enabled=1,t1134_candidate_lift_cpp_core_enabled=1;
}
using Core=void(*)(uint64_t*,unsigned char*);
static Core paths[]={t1134_current_t1111_f_arm_core,t1134_current_t1111_f_cpp_arm_core,t1134_candidate_t1111_f_cpp_arm_core};
"""
probe=probe.replace('static bool verify(',declarations+'\nstatic bool verify(')
needle='    arm_count=cpp_count=0;t1111_v_last_rip=0;'
probe=probe.replace(needle,"""    uint64_t initial[96];unsigned char initial_ctx[160],initial_mem[7][8192];
    memcpy(initial,sb,768);memcpy(initial_ctx,cb,160);
    for(unsigned k=0;k<7;k++)memcpy(initial_mem[k],arena_b+x.ranges[k].address,x.ranges[k].size);
"""+needle)
needle='    if(mutation<0){\n        if(!same_state(sa,ca,y.state,y.context))return false;';assert needle in probe
probe=probe.replace(needle,"""    for(unsigned variant=1;variant<3;variant++){
        memcpy(sb,initial,768);memcpy(cb,initial_ctx,160);
        for(unsigned k=0;k<7;k++)memcpy(arena_b+x.ranges[k].address,initial_mem[k],x.ranges[k].size);
        paths[variant](sb,cb);
        if(!same_state(sa,ca,sb,cb)){fail("production_equivalence",variant);return false;}
        for(auto &r:x.ranges)if(memcmp(arena_a+r.address,arena_b+r.address,r.size)){fail("production_memory",variant);return false;}
    }
"""+needle)
start=probe.index('    // Only uninstrumented entrypoints are timed.');end=probe.index('    begin=now_ns();unsigned cycles=0;',start)
probe=probe[:start]+r"""    if(getenv("T1134_VERIFY_ONLY")){
      log_line("RESULT PASS real=%u mutations=%u covered=%u/186 soak_requested=0 soak_elapsed_ns=0 output_roundtrip=PASS local_core_only=1\n",real_pass,mutation_pass,covered);fclose(journal);return 0;
    }
    uint64_t pinned=t1134_affinity();
    for(unsigned round=0;round<144;round++){
        uint64_t elapsed[3]={},restore_ns=0,wall=now_ns();unsigned calls=0,cpu_before=t1134_cpu();long freq_before=t1134_freq(cpu_before);
        for(unsigned i=0;i<32;i++)for(unsigned rep=0;rep<128;rep++){
            for(unsigned step=0;step<3;step++){
                unsigned v=(round+rep+((round&1)?2-step:step))%3;
                alignas(16) uint64_t state[96];unsigned char ctx[160];
                uint64_t t=now_ns();setup(cases[i].before,arena_b,state,ctx);restore_ns+=now_ns()-t;
                t=now_ns();paths[v](state,ctx);elapsed[v]+=now_ns()-t;
            }calls++;
        }
        wall=now_ns()-wall;unsigned cpu_after=t1134_cpu();uint64_t mask=t1134_affinity();long freq_after=t1134_freq(cpu_after);
        log_line("COMPARE phase=%s round=%u calls_per_path=%u arm_ns=%llu current_ns=%llu candidate_ns=%llu restore_ns=%llu wall_ns=%llu cpu_before=%u cpu_after=%u mask=%llu freq_before_khz=%ld freq_after_khz=%ld verifier=OFF adapter=INCLUDED subtraction=NONE local_core_only=1\n",round<128?"warm":"measure",round,calls,(unsigned long long)elapsed[0],(unsigned long long)elapsed[1],(unsigned long long)elapsed[2],(unsigned long long)restore_ns,(unsigned long long)wall,cpu_before,cpu_after,(unsigned long long)mask,freq_before,freq_after);
        if(mask!=pinned||cpu_before!=cpu_after||!(mask&(1ull<<cpu_after))){fail("affinity_changed");return 30;}
    }
"""+probe[end:]
(O/'probe.cpp').write_text(probe)
main=checked(P/'sources/main.cpp').read_text().replace('#include "probe.h"','#include "probe.h"\n#include "platform.h"').replace('    return t1111_probe_run(argv[1]','    t1134_platform_init();\n    return t1111_probe_run(argv[1]');(O/'main.cpp').write_text(main)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++']
for name,src in [('probe',O/'probe.cpp'),('main',O/'main.cpp'),('platform',T/'platform.cpp')]:
 obj=O/(name+'.o');run(cc+['-O2','-g','-I'+str(O),'-I'+str(P/'sources'),'-I'+str(T),'-DT1111_SOURCE_ID="T1134-ordered"','-c',str(src),'-o',str(obj)]);objects.insert(0,obj)
run(cc+['-static']+[str(x) for x in objects]+['-o',str(O/'compare.elf')])
(O/'build.json').write_text(json.dumps(dict(commands=commands,inputs=inputs,sources={str(p.relative_to(R)):sha(p) for p in T.glob('*') if p.is_file()},elf_sha256=sha(O/'compare.elf'),scope='Thor only; no NRO, library or runtime changes; original ARM64 object unchanged',text_unchanged_after_namespacing=True),indent=2));print('BUILD PASS',O)
