"""Independent allocator series: real VMA/fake Vulkan, persistence, and compile-only Switch."""
from pathlib import Path
import subprocess,json,sys,os,hashlib
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False);commands=[]
def run(cmd,label,env=None):
 cmd=list(map(str,cmd));p=subprocess.run(cmd,cwd=r,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/(label+'.log')).write_text(p.stdout);commands.append({'command':cmd,'rc':p.returncode});(out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');assert p.returncode==0,p.stdout[-4500:]
for name in ['lift_session','lift_profile_integration']:
 run(['gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-Iruntime/switch/source','-c','runtime/switch/source/'+name+'.c','-o',out/(name+'.host.o')],name+'-host')
flags=['-std=c++20','-O2','-pthread','-I'+str(r/'runtime/switch/source'),'-I'+str(r/'renderer/switch_videocore/include'),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include']
run(['g++',*flags,r/'tests/e2_memory_metrics/test.cpp',out/'lift_session.host.o',out/'lift_profile_integration.host.o','-o',out/'test'],'host-build');run([out/'test'],'host-run')
for name in ['lift_session','lift_profile_integration']:
 run(['gcc','-std=gnu11','-O2','-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-Iruntime/switch/source','-c','runtime/switch/source/'+name+'.c','-o',out/(name+'.san.o')],name+'-san')
run(['g++',*flags,'-g','-fsanitize=address,undefined','-fno-sanitize-recover=all','-no-pie',r/'tests/e2_memory_metrics/test.cpp',out/'lift_session.san.o',out/'lift_profile_integration.san.o','-o',out/'test-san'],'san-build');run([out/'test-san'],'san-run')
run(['bash','scripts/test_profile_session.sh'],'profile-regressions')
env=dict(os.environ,T8_OVERLAY_ROOT=str(out/'switch'),T8_DRAIN_OVERLAY_INPUT=str(r/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY='/home/icasula/e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a')
run(['python3','scripts/t8_prepare_overlay.py'],'prepare',env)
run(['python3','scripts/test_callback_drain_switch.py',out/'switch'],'switch-backend-scheduler')
(out/'source-hashes.json').write_text(json.dumps({str(p.relative_to(r)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [r/'runtime/switch/source/lift_memory_metrics.h',r/'renderer/switch_videocore/include/t8_memory_metrics.h',r/'runtime/switch/source/lift_profile_integration.c',r/'renderer/switch_videocore/abi/backend.cpp',r/'runtime/switch/source/lift_session.c']},indent=2)+'\n')
print('MEMORY_SERIES_HOST_REAL_VMA_FAKE_VULKAN_O2_ISA_PASS',flush=True)
