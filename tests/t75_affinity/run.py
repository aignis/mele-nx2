#!/usr/bin/env python3
"""Actual T75 binding/09b serializer with SVC models; never Horizon evidence."""
from pathlib import Path
import subprocess,argparse,json,re,hashlib
r=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);commands=[]
def run(cmd,label,cwd=r):
 q=subprocess.run([str(x) for x in cmd],cwd=cwd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/(label+'.log')).write_text(q.stdout);commands.append({'command':[str(x) for x in cmd],'cwd':str(cwd),'rc':q.returncode});assert q.returncode==0,(label,q.stdout);return q.stdout
src=r/'runtime/switch/source';inc=['-I'+str(r/'tests/e1_b5/affinity_mock'),'-I'+str(src)];flags=['-O2','-g','-Wall','-Wextra','-Werror','-pthread','-DLIFT_2C0_TEST','-DLIFT_T73_SIX_CORE',*inc];exe=a.out/'policy'
run(['gcc',*flags,'-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',r/'tests/t75_affinity/policy.c',src/'lift_2c0.c','-Wl,--wrap=abort','-o',exe],'policy-build');run([exe],'policy')
# Exercise the exact native worker readback function with a migrated CPU.
threads=(src/'lift_threads.c').read_text();start=threads.index('static int native_verify_affinity(');end=threads.index('\n#endif',start)
native=a.out/'native-readback.c';native.write_text('#define main original_policy_main\n#include "'+str(r/'tests/t75_affinity/policy.c')+'"\n#undef main\nstatic uint64_t native_authorized_mask;\nResult svcGetThreadId(u64 *out,Handle h){(void)h;*out=123;return 0;}\n'+threads[start:end]+\
'\nint main(void){for(int preferred=0;preferred<4;preferred++){reset(0x3f);native_authorized_mask=allowed;svcSetThreadCoreMask(CUR_THREAD_HANDLE,preferred,allowed);observed_override=(preferred+1)%4;assert(!native_verify_affinity(7,preferred,9));mask=1ull<<preferred;assert(native_verify_affinity(7,preferred,9));mask=allowed;observed_override=63;assert(native_verify_affinity(7,preferred,9));}puts("T75_NATIVE_MIGRATED_WORKER_READBACK_PASS");return 0;}\n')
native_exe=a.out/'native-readback';run(['gcc',*flags,'-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',native,src/'lift_2c0.c','-Wl,--wrap=abort','-o',native_exe],'native-build');run([native_exe],'native-migration')
exe=a.out/'telemetry';run(['gcc',*flags,'-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',r/'tests/t75_affinity/telemetry.c',src/'lift_2c0.c',src/'lift_session.c',src/'lift_profile_integration.c','-Wl,--wrap=abort','-o',exe],'telemetry-build')
for mode in ['normal','unavailable']:
 case=a.out/mode;case.mkdir();log=case/'telemetry.log';run([exe,log,mode],'telemetry-'+mode,case);text=log.read_text()
 if mode=='normal':
  lines=[x for x in text.splitlines() if ' SAMPLER ' in x];assert len(lines)==3
  for line in lines:
   v=dict(re.findall(r'(\w+)=([^\s]+)',line))
   for role,core in [('guest',0),('cp',4),('pending_ops',4),('audio',5),('input',5),('aux',5)]:
    assert int(v[role+'_chosen'],16)==1<<core and int(v[role+'_after'],16)==0x3f and int(v[role+'_core'])==0 and int(v[role+'_ideal'])==core
   assert 'build=' in line and 'run=' in line and 'tick=' in line
 else:assert 'FATAL_AFFINITY' in text and 'guest_rc=0,0,0,fffffffe,0' in text
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';objects=[]
for name in ['lift_2c0','lift_profile_integration','lift_session','lift_threads','lift_nro_io','lift_perf','runtime_lift']:
 obj=a.out/(name+'.o');run([cc+'gcc','-O2','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-D__SWITCH__','-DLIFT_NATIVE_2CORE','-DLIFT_T73_SIX_CORE','-DLIFT_VIDEOCORE','-DME1_AUDIO=1','-DLIFT_SYNC_CHECKS','-I/opt/devkitpro/libnx/include','-I'+str(src),'-I'+str(r/'runtime/bare'),'-I/home/icasula/e2-t24-menu-perf/runtime/switch/build-24-ME1-videocore-menu-perf-ref','-c',src/(name+'.c'),'-o',obj],name+'-sdk');asm=run([cc+'objdump','-d',obj],name+'-isa');assert 'tpidr_el0' not in asm.lower();objects.append({'path':str(obj),'sha256':hashlib.sha256(obj.read_bytes()).hexdigest(),'mrs_tpidr_el0':0})
result={'task':'T75','status':'PASS_COMPONENT_ONLY','scope':'Actual binder/serializer with SVC models. No Horizon execution or final NRO.','base_T61':'12112bea','six_core_example':{'effective':'0x3f','guest':'0xf','preferred_cp_pending':4,'preferred_audio_input_aux':5,'applied_all_roles':'0x3f'},'partial_masks':'Require six granted bits; sparse masks select by ordinal, no downgrade. Native owner mask rejects >32-bit grants.','tests':['1024 mask subsets','all 6 role bindings','8 SVC/readback/current-CPU/ideal failure modes per role','observed CPU 3 accepted for all six roles despite different preferences','fatal outside record mutex','09b persisted samples after startup','missing rights persisted before abort','ASan/UBSan'],'objects':objects,'commands':commands,'ftp':'BLOCKED_T65_MUST_PASS_T37','QEMU':'T61 common ad4 reference only. Four-owner target has not been composed; no new guest threads or guest code.'};(a.out/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('T75_COMPONENT_PASS')
