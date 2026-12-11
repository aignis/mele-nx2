import pathlib,subprocess,sys,json,hashlib
R=pathlib.Path(sys.argv[1]);O=pathlib.Path(sys.argv[2]);O.mkdir(parents=True,exist_ok=True);B=pathlib.Path('/tmp/me1-build/t3620/contracts');B.mkdir(parents=True,exist_ok=True)
H=R/'renderer/base133/layers/01';RT=R/'runtime/switch/source';logs=[]
def run(cmd,name):
 p=subprocess.run(cmd,capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(p.stdout+p.stderr);print(name,p.returncode,p.stdout,p.stderr[-2000:] if p.returncode else '',flush=True);assert p.returncode==0;logs.append(dict(command=cmd,rc=p.returncode))
s=(H/'backend.cpp').read_text();start=s.index('extern "C" int lift_vc_presentation_snapshot(');end=s.index('\n}',start)+2;provider=s[start:end]
(B/'provider.cpp').write_text('#include "t8_frame_profile.h"\n#include <cassert>\n'+provider+r'''
int main(){using namespace T8::Profile;LiftVcPresentationSnapshot out{};
 assert(!lift_vc_presentation_snapshot(nullptr));assert(!lift_vc_presentation_snapshot(&out));
 out.size=sizeof(out);out.version=2;assert(!lift_vc_presentation_snapshot(&out));out.version=1;
 snapshots.Reset();assert(!lift_vc_presentation_snapshot(&out));
 LiftVcProfile delta{};delta.frames=1;
 assert(snapshots.PublishOutcome(delta,1,1,1,1,1,false,true,1));
 assert(lift_vc_presentation_snapshot(&out));assert(out.profile.frames==1&&out.completed==1&&out.images==1&&out.host_sequence==1&&out.last_sequence==1);
 assert(!snapshots.PublishOutcome(delta,1,1,1,1,1,false,true,2));
 LiftVcProfile zero{};assert(snapshots.PublishOutcome(zero,1,2,2,1,2,false,false,1));
 assert(lift_vc_presentation_snapshot(&out));assert(out.profile.frames==1&&out.failed==1&&out.completed==1&&out.last_sequence==2);
 assert(snapshots.PublishOutcome(delta,1,3,1,1,3,false,true,2));
 assert(lift_vc_presentation_snapshot(&out));assert(out.images==2&&out.host_sequence==2&&out.profile.frames==2);
 snapshots.Reset();assert(!lift_vc_presentation_snapshot(&out));
 puts("PASS exact real provider, guards, images/failure/repeated buffer accounting, duplicate rejection and reset");}
''')
run(['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(H),'-I'+str(RT),str(B/'provider.cpp'),'-o',str(B/'provider')],'provider-compile');run([str(B/'provider')],'provider')
f=(R/'scripts/t3059/fixture.cpp').read_text().replace('if(!blank)slots.Presented(success);','if(!blank && success)slots.Presented();')
(B/'fixture.cpp').write_text(f)
run(['clang++-19','-std=c++23','-O1','-g','-pthread','-fsanitize=address,undefined','-I'+str(H),'-I'+str(RT),str(B/'fixture.cpp'),'-o',str(B/'fixture')],'publication-compile');run([str(B/'fixture'),str(O/'present-waits.jsonl')],'publication')
(B/'layout.cpp').write_text('#include "t8_frame_profile.h"\nstatic_assert(sizeof(T8::Profile::Snapshots)==0x480);\nextern "C" char t3620_snapshot_size[sizeof(T8::Profile::Snapshots)];char t3620_snapshot_size[sizeof(T8::Profile::Snapshots)];\n')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=gnu++23','-O2','-D__SWITCH__','-DLIFT_T73_SIX_CORE','-I'+str(H),'-I'+str(RT),'-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-mcpu=cortex-a78c+crypto','-mtp=soft','-c',str(B/'layout.cpp'),'-o',str(B/'layout.o')],'layout')
base=subprocess.check_output(['git','-C',str(O.parent.parent),'show','c5b73d3c:renderer/base133/layers/01/backend.cpp'],text=True)
clean=s.removeprefix('extern "C" void lift_async_present_handoff(void);\n').replace('lift_async_present_handoff();','').removesuffix('\nextern "C" int lift_vc_is_cp_thread(void){return context && context->gpu && context->gpu->IsCpThread();}\n')
assert clean==base
(O/'result.json').write_text(json.dumps(dict(status='PASS_COHERENT_CONTROL_PRESENTATION_CONTRACT',snapshot_bytes=0x480,provider_sha256=hashlib.sha256(provider.encode()).hexdigest(),backend_exact_control_plus_hooks=True,commands=logs,limits='CPU contracts and Switch compile-time layout, no GPU execution or physical correctness claim'),indent=2))
