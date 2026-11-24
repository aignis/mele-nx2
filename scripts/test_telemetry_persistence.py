#!/usr/bin/env python3
import hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False);commands=[]
def run(cmd,label):
 cmd=list(map(str,cmd));r=subprocess.run(cmd,cwd=root,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(r.stdout);commands.append({'command':cmd,'rc':r.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert r.returncode==0,r.stdout[-4000:]
run(['bash','scripts/test_profile_session.sh'],'profile-regressions')
run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Iruntime/switch/source','runtime/switch/test/test_telemetry_io.c','runtime/switch/source/lift_session.c','-Wl,--wrap=open','-Wl,--wrap=write','-Wl,--wrap=fsync','-o',out/'io-test'],'io-build')
for mode in ['', 'open','write','fsync']:run([out/'io-test',*([mode] if mode else [])],'io-'+(mode or 'normal'))
run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-DLIFT_SESSION_COLLISION_TEST','-Iruntime/switch/source','runtime/switch/test/test_profile_integration.c','runtime/switch/source/lift_profile_integration.c','-Wl,--wrap=fsync','-o',out/'fatal-collision-test'],'fatal-collision-build')
run([out/'fatal-collision-test'],'fatal-collision')
run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-pthread','-Iruntime/switch/source','runtime/switch/test/test_partial_ownership.c','-Wl,--wrap=open','-Wl,--wrap=write','-Wl,--wrap=close','-o',out/'partial-test'],'partial-build')
run([out/'partial-test'],'partial-concurrent');run([out/'partial-test','endfail'],'partial-end-failure')
# Only expose the existing mutex to the host test; method bodies remain verbatim.
inc=out/'include';inc.mkdir();header=root/'renderer/switch_videocore/include/t8_frame_profile.h';(inc/header.name).write_text(header.read_text().replace('class Snapshots {','class Snapshots { public:'))
run(['g++','-std=c++20','-O2','-pthread','-I'+str(inc),'-Iruntime/switch/source','runtime/switch/test/test_telemetry_snapshot_busy.cpp','-o',out/'snapshot-test'],'snapshot-build');run([out/'snapshot-test'],'snapshot-busy')
run(['gcc','-std=gnu11','-O2','-pthread','-Iruntime/switch/source','runtime/switch/test/test_affinity_snapshot_busy.c','-o',out/'affinity-test'],'affinity-build');run([out/'affinity-test'],'affinity-busy')
# For the production object use unmodified headers with precedence over the old overlay.
(inc/'t8_dirty_scanner.h').write_bytes((root/'renderer/switch_videocore/include/t8_dirty_scanner.h').read_bytes());(inc/header.name).write_bytes(header.read_bytes());(inc/'lift_vc_profile.h').write_bytes((root/'runtime/switch/source/lift_vc_profile.h').read_bytes())
old=Path('/home/icasula/e1-b5-finalclose-build-20261124/commands.json');c=next(x['command'] for x in json.loads(old.read_text()) if x['command'][0].endswith('aarch64-none-elf-g++') and '-c' in x['command']);flags=c[1:c.index('-c')];assert '-O2' in flags
run([c[0],'-I'+str(inc),*flags,'-c',root/'renderer/switch_videocore/abi/backend.cpp','-o',out/'backend.cpp.o'],'backend-O2')
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';run(['python3','scripts/lift_session_build.py','prepare','--header',out/'lift_build_identity.h'],'identity')
for name in ['lift_session','lift_nro_io','lift_profile_integration','lift_2c0']:
 run([cc,'-O2','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-fPIE','-D__SWITCH__','-DLIFT_VIDEOCORE','-DLIFT_GFX=1','-DME1_AUDIO','-DLIFT_NOLOG','-DLIFT_TRACE_RING=0','-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-Iruntime/switch/source','-Iruntime/bare','-I'+str(out),'-c','runtime/switch/source/'+name+'.c','-o',out/(name+'.o')],name+'-O2')
for obj in out.glob('*.o'):
 asm=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d',str(obj)],text=True).lower()
 assert not any(x in asm for x in ['tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']),obj
(out/'hashes.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.o')},indent=2)+'\n')
print('TELEMETRY_HOST_O2_ISA_PASS objects=5 MRS_TPIDR_EL0=0',flush=True)
