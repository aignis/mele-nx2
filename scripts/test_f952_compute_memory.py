"""Host-only contract checks; no GPU submit and no production build changes."""
from pathlib import Path
import argparse,hashlib,json,subprocess
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=Path('out/e3-compute-memory-contract-v2'));a=p.parse_args();r=Path(__file__).resolve().parents[1];o=a.out.resolve();assert r/'out' in o.parents;o.mkdir(parents=True,exist_ok=True)
source=r/'renderer/offscreen/f952_compute_memory_test.cpp';package=r/'out/e3-gcn-nro-final-v4/ME1-GCN-F952-resources.bin';code=r/'out/e3-cache-inputs-original-metadata/ME1-CACHE-F952-program.bin';exe=o/'memory-contract.exe'
cmd=['C:/Program Files/LLVM/bin/clang++.exe','-std=c++23','-O2','-I'+str(r/'out/e3-nonsparse-source/coherent/src'),'-IC:/src/shadPS4/externals/xxhash',str(source),'-o',str(exe)];build=subprocess.run(cmd,capture_output=True,text=True);(o/'build.txt').write_text(build.stdout+build.stderr);build.check_returncode()
run=[str(exe),str(package),str(code)];proc=subprocess.run(run,capture_output=True,text=True,timeout=60);(o/'run.txt').write_text(proc.stdout+proc.stderr)
files=[source,r/'renderer/offscreen/f952_compute_memory.h',r/'renderer/offscreen/f952_compute_fixture.h',r/'renderer/offscreen/guest_memory.h',r/'renderer/replay/sha256.h',Path(__file__),package,code,exe]
passed=proc.returncode==0 and 'HOST_BOUNDARY_PASS negatives=11 gpu_executed=0' in proc.stdout
result=dict(build=cmd,run=run,exit=proc.returncode,passed=passed,gpu_executed=False,fences='simulated only',files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files]);(o/'results.json').write_text(json.dumps(result,indent=2));print(proc.stdout[-400:]);assert passed
