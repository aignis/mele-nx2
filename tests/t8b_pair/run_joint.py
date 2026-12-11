from pathlib import Path
import subprocess,json
project=Path(__file__).resolve().parents[2];root=Path.home()/'e3-t8b-pair-20261123';e2=root/'e2';out=root/'joint';out.mkdir(exist_ok=True);results=[]
def run(command,label):
 r=subprocess.run(command,capture_output=True,text=True);(out/(label+'.log')).write_text(r.stdout+r.stderr);results.append(dict(command=command,exit=r.returncode));(out/'results.json').write_text(json.dumps(results,indent=2));print(label,r.returncode,r.stdout,flush=True)
 if r.returncode:print(r.stderr);raise SystemExit(r.returncode)
flags=['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer','-pthread','-DLIFT_VIDEOCORE','-I'+str(e2/'runtime/switch/source')]
for name in ['lift_videocore_bridge','lift_render_job']:run(['clang-19',*flags,*(['-Dfree=bridge_test_free'] if name=='lift_videocore_bridge' else []),'-c',str(e2/'runtime/switch/source'/(name+'.c')),'-o',str(out/(name+'.o'))],name)
run(['clang++-19',*flags,'-std=c++23','-DT8B_SUBMIT_TEST','-I'+str(project/'tests/t8b_spans'),'-I'+str(project/'renderer/switch_videocore/abi'),str(project/'renderer/switch_videocore/abi/backend.cpp'),str(project/'tests/t8b_pair/joint.cpp'),str(out/'lift_videocore_bridge.o'),str(out/'lift_render_job.o'),'-o',str(out/'joint')],'compile')
run([str(out/'joint')],'test')
