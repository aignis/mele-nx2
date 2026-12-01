import json,subprocess,hashlib
from pathlib import Path
out=Path('/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-fix');tmp=Path('/tmp/me1-build/t1656');tmp.mkdir(parents=True,exist_ok=True)
repo='/mnt/v/masseffect/me1-sw2/.git';commit='ecb9256e';meta=json.loads((out/'effective-sources.json').read_text());base=meta['objects']['lift_session.o']['compile_command'];flags=base[1:base.index('-MF')];flags=[f for f in flags if f!='-MD']
# Export committed bytes, including headers; do not compile checkout CRLF.
paths=['runtime/switch/source/lift_session.c','runtime/switch/source/lift_session.h','runtime/switch/source/lift_overlay.c','runtime/switch/profiler/switch_capture.c','runtime/switch/profiler/capture.h','runtime/switch/profiler/driver_profile.h','runtime/switch/profiler/profiler.c','runtime/switch/profiler/profiler.h']
for p in paths:
 data=subprocess.check_output(['git','--git-dir='+repo,'show',commit+':'+p]);(tmp/Path(p).name).write_bytes(data)
headers=subprocess.check_output(['git','--git-dir='+repo,'ls-tree','-r','--name-only',commit,'runtime/switch/source']).decode().splitlines()
for p in headers:
 if p.endswith('.h'):(tmp/Path(p).name).write_bytes(subprocess.check_output(['git','--git-dir='+repo,'show',commit+':'+p]))
flags=['-I/opt/devkitpro/portlibs/switch2/include']+flags
rows=[]
for name in ['lift_session','profiler','switch_capture','lift_overlay']:
 src=tmp/(name+'.c');obj=tmp/(name+'.o');cmd=[base[0],'-I'+str(tmp)]+flags+['-DPF_BUILD_ENABLE=1','-c',str(src),'-o',str(obj)]
 r=subprocess.run(cmd,capture_output=True,text=True);(out/(name+'-t1656-build.log')).write_text(r.stdout+r.stderr)
 row={'source':str(src),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'commit':commit,'command':cmd,'exit':r.returncode}
 if not r.returncode: row['object_sha256']=hashlib.sha256(obj.read_bytes()).hexdigest();(out/(name+'-t1656.o')).write_bytes(obj.read_bytes())
 rows.append(row)
(out/'t1656-objects.json').write_text(json.dumps(rows,indent=2));print([(r['source'],r['exit']) for r in rows])
