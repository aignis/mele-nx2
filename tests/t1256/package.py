from pathlib import Path
import subprocess,shutil,json,hashlib,difflib
R=Path(__file__).resolve().parents[2];O=R/'out/t1256';P=Path('/home/icasula/e2-t1214-profiler');S=R/'runtime/switch/source';D=Path('/mnt/v/masseffect/me1-sw2/out/t1256')
assert not D.exists(),D
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert not subprocess.check_output(['git','status','--porcelain'],cwd=R,text=True).strip()
original={'lift_threads.c':P/'out/t1214/overlay/lift_threads.c','lift_session.c':P/'out/t1214/overlay/lift_session.c'}
B=Path('/home/icasula/e2-t72-all-in-one/runtime/switch/source')
for name in ['lift_overlay.c','lift_overlay.h','lift_2c0.c','lift_2c0.h']:original[name]=B/name
patch=''
for name,f in original.items():patch+=''.join(difflib.unified_diff(f.read_text().splitlines(True),(S/name).read_text().splitlines(True),fromfile='original104/'+name,tofile='candidate/'+name))
for name in ['lift_registered_cpu.c','lift_registered_cpu.h']:patch+=''.join(difflib.unified_diff([], (S/name).read_text().splitlines(True),fromfile='/dev/null',tofile='candidate/'+name))
(O/'candidate-effective104.patch').write_text(patch)
source=O/'source';source.mkdir(exist_ok=True)
for name in list(original)+['lift_registered_cpu.c','lift_registered_cpu.h']:shutil.copy2(S/name,source/name)
shutil.copytree(R/'tests/t1256',O/'tests',dirs_exist_ok=True)
subprocess.run(['git','bundle','create',str(O/'candidate.bundle'),'9f3e300b5535c1493ac01b1fd783204652d9791f..HEAD'],cwd=R,check=True)
shutil.copytree(O,D)
files={str(f.relative_to(D)):{'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in D.rglob('*') if f.is_file()}
receipt={'task':'T1256 (metricas CPU registradas)','commit':commit,'branch':'e1/t1256-cpu-metrics','files':files,'checks':['Host ASan UBSan PASS','ARM64 QEMU mocked Horizon PASS','Overlay config/menu PASS','Switch compile PASS','Exact104 control allocated bytes and relocations 4/4 PASS'],'pending':['E2 clean composition and review','Horizon C4/C5 Results','OFF/ON overhead measurement'],'physical':False,'FTP':False}
(D/'receipt.json').write_text(json.dumps(receipt,indent=2))
for name,v in files.items():assert hashlib.sha256((D/name).read_bytes()).hexdigest()==v['sha256']
(D/'verification.log').write_text(f'PASS {len(files)} artifacts SHA256 verified\nCommit {commit}\nNRO composition and review PENDING E2; not a physical or performance validation.\n')
print('PASS package',len(files),'artifacts',D)
