"""ARM64 synthetic calibration producer/JSON regression; no console claim."""
import json, pathlib, subprocess
root=pathlib.Path(__file__).resolve().parents[2]
out=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3296');out.mkdir(parents=True,exist_ok=True)
build=pathlib.Path('/tmp/me1-build/t3296');build.mkdir(parents=True,exist_ok=True)
cmd=['aarch64-linux-gnu-gcc','-std=c11','-O2','-I'+str(root/'runtime/switch/source'),str(root/'tests/t3015/walk.c'),str(root/'runtime/switch/source/lift_calibration.c'),'-o',str(build/'walk')]
subprocess.run(cmd,check=True)
r=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(build/'walk')],cwd=out,capture_output=True,text=True)
(out/'qemu.log').write_text(r.stdout+r.stderr);r.check_returncode()
expected={'valid':'complete','large':'complete','unsupported':'property_not_supported','invalid':'invalid_data','read':'read_failed','final-read':'read_failed','mutation':'changed_during_snapshot','budget':'read_budget_exhausted'}
for name,status in expected.items():
 d=json.loads((out/(name+'.json')).read_text());assert d['point_status']==status and d['scene_ready'] is None and d['point_accepted']==(status=='complete')
print(r.stdout,end='');print('PASS producer status -> files -> JSON: '+str(len(expected))+' cases; unknown scene stays null')
