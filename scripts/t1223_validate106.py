from pathlib import Path
import subprocess,json,sys,concurrent.futures,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1223-compose106';D=R/'runtime/switch/build-106-lto-runtime-ME1';E=D/'106-lto-runtime-ME1-nx2.elf';N=R/'dist/106-lto-runtime-ME1.nro'
def run(c,n):
 with (O/n).open('w') as f:subprocess.run(list(map(str,c)),stdout=f,stderr=f,check=True,cwd=R)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 jobs=[pool.submit(run,['python3',R/'scripts/check_nro.py',N,E],'check_nro.log'),pool.submit(run,['python3',R/'scripts/e2_audit_09_isa.py',E,O/'isa.json'],'isa.log'),pool.submit(run,['python3',R/'scripts/t1223_binary106.py',E,N,O/'binary'],'binary.log')]
 for j in jobs:j.result()
assert not json.loads((O/'isa.json').read_text())['prohibited']
print('CHECK_NRO ISA BINARY PASS',flush=True)
