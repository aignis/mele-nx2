from pathlib import Path
import subprocess,json,hashlib,time,shutil
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2873');G=O/'generated';B=Path('/home/icasula/me1-build/t2873');B.mkdir(parents=True,exist_ok=True)
for n in ['machine.h','bank.cpp','clock.h']:shutil.copyfile(W/'tests/t2873'/n,G/n)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
inputs={n:sha(G/n) for n in ['tree.cpp','machine.h','bank.cpp','recomp_context.h']}
rows=[]
for mode,cc,opts,runner in [('native','g++',['-O1','-g','-fsanitize=undefined,address'],[]),('qemu','/usr/lib/llvm-19/bin/clang++',['--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-fno-exceptions','-fno-rtti','-O2','-static','-march=armv8-a'],['qemu-aarch64-static','-cpu','max'])]:
 binary=B/(mode+'.elf');cmd=[cc,'-std=c++17','-fno-strict-aliasing',*opts,'-I'+str(G),str(G/'tree.cpp'),str(G/'bank.cpp'),'-o',str(binary)]
 p=subprocess.run(cmd,capture_output=True,text=True);(O/(mode+'-compile.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-5000:]
 start=time.monotonic();p=subprocess.run([*runner,str(binary)],capture_output=True,text=True,timeout=120);(O/(mode+'-run.log')).write_text(p.stdout+p.stderr)
 assert p.returncode==0,(mode,p.returncode,p.stdout,p.stderr)
 dest=O/(mode+'.elf');shutil.copyfile(binary,dest)
 rows.append(dict(mode=mode,command=cmd,run=[*runner,str(binary)],elapsed_seconds=time.monotonic()-start,sha256=sha(dest),result=p.stdout))
assert all(sha(G/n)==h for n,h in inputs.items())
result=dict(task='T2873',status='PASS_INITIAL_EXECUTABLE_TREE_NOT_CORPUS_PARITY',inputs=inputs,runs=rows,coverage=json.loads((G/'coverage.json').read_text()))
(O/'execution.json').write_text(json.dumps(result,indent=2));print(json.dumps(rows,indent=2))
