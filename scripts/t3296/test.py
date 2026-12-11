"""ARM64 synthetic calibration producer/JSON regression; no console claim."""
import json, pathlib, subprocess, hashlib
root=pathlib.Path(__file__).resolve().parents[2]
out=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t3296');out.mkdir(parents=True,exist_ok=True)
build=pathlib.Path('/tmp/me1-build/t3296');build.mkdir(parents=True,exist_ok=True)
cmd=['aarch64-linux-gnu-gcc','-std=c11','-O2','-I'+str(root/'runtime/switch/source'),str(root/'tests/t3015/walk.c'),str(root/'runtime/switch/source/lift_calibration.c'),'-o',str(build/'walk')]
git=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git']
commit=subprocess.check_output(git+['rev-parse','e1/t3296-calibration'],text=True).strip()
sources={}
for rel in ['runtime/switch/source/lift_calibration.c','runtime/switch/source/lift_calibration.h','tests/t3015/walk.c','tests/t3015/point_base.c']:
 data=(root/rel).read_bytes();blob=subprocess.check_output(git+['show',commit+':'+rel]);assert data.replace(b'\r\n',b'\n')==blob.replace(b'\r\n',b'\n')
 target=build/'src'/rel;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(blob)
 data=target.read_bytes();assert data==blob
 sources[rel]=hashlib.sha256(data).hexdigest()
cmd=[v.replace(str(root),str(build/'src')) for v in cmd]
subprocess.run(cmd,check=True)
(out/'build.json').write_text(json.dumps({'commit':commit,'sources':sources,'command':cmd,'binary_sha256':hashlib.sha256((build/'walk').read_bytes()).hexdigest()},indent=2))
r=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(build/'walk')],cwd=out,capture_output=True,text=True)
(out/'qemu.log').write_text(r.stdout+r.stderr);r.check_returncode()
expected={'valid':'complete','large':'complete','unsupported':'property_not_supported','invalid':'invalid_data','read':'read_failed','final-read':'read_failed','mutation':'changed_during_snapshot','budget':'read_budget_exhausted'}
for name,status in expected.items():
 d=json.loads((out/(name+'.json')).read_text());assert d['point_status']==status and d['scene_ready'] is None and d['point_accepted']==(status=='complete')
print(r.stdout,end='');print('PASS producer status -> files -> JSON: '+str(len(expected))+' cases; unknown scene stays null')
