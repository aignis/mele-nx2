"""QEMU exercises actual PSF provider with positive/negative disposable working copies."""
from pathlib import Path
import sys,json,hashlib,subprocess,shutil,tempfile
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');O=R/'out/t1943-thor-console-load';T=Path('/tmp/me1-build/t1943');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=W/'scripts/t1943/enum_test.c';blob=subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1943/enum_test.c']);assert sha(source)==hashlib.sha256(blob).hexdigest()
m=json.loads((O/'manifest.json').read_text());platform=O/'platform.o';assert sha(platform)==next(x['sha256'] for x in m['new_objects'] if Path(x['path']).name=='platform.o')
obj=T/'enum-test.o';cmd=['aarch64-linux-gnu-gcc','-O1','-g','-c',str(source),'-o',str(obj)];subprocess.run(cmd,check=True)
exe=T/'enum-test';link=['aarch64-linux-gnu-gcc','-static','-pthread',str(obj),str(platform),m['savedata_archive']['path'],'-L/home/icasula/e2-t238-toolchain/usr/lib/gcc-cross/aarch64-linux-gnu/13','-lstdc++','-o',str(exe)];subprocess.run(link,check=True)
rows=[]
for missing in [False,True]:
 root=Path(tempfile.mkdtemp(prefix='enum-negative-' if missing else 'enum-positive-',dir=T))/'savedata'
 shutil.copytree(O/'seed',root,ignore=shutil.ignore_patterns('M1.John00@AutoSave') if missing else None)
 q=subprocess.run(['qemu-aarch64-static',str(exe),str(root)],capture_output=True,text=True,timeout=10);name='enum-negative' if missing else 'enum-positive';(O/(name+'.log')).write_text(q.stdout+q.stderr)
 assert q.returncode==(1 if missing else 0),(name,q.stdout,q.stderr)
 rows.append(dict(name=name,returncode=q.returncode,log_sha256=sha(O/(name+'.log')),test_root=str(root)))
(O/'enum-test.json').write_text(json.dumps(dict(task='T1943',status='PASS_ENUM_GATE_QEMU',compile_command=cmd,link_command=link,source_commit=C,source_sha256=sha(source),platform_sha256=sha(platform),archive=m['savedata_archive'],executable_sha256=sha(exe),cases=rows),indent=2)+'\n');print('PASS: effective provider enumerates manual+autosave; missing autosave blocks script')
