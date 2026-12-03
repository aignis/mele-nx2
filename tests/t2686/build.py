from pathlib import Path
import sys,argparse,subprocess,json,hashlib,shutil,fcntl
D=Path(__file__).resolve().parent;W=D.parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;B=Path('/tmp/me1-build/t2686');B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
identity=json.loads((O/'identity.json').read_text())
for row in identity['sources']:
 blob=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',identity['commit']+':'+row['path']],stderr=subprocess.DEVNULL)
 assert hashlib.sha256(blob).hexdigest()==sha(W/row['path'])==row['sha256']
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2','-fno-exceptions','-fno-rtti','-march=armv8.4-a','-Werror','-Wall','-Wextra','-Wno-unused-label','-Wno-unused-function']
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)))
 with (O/name).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT,timeout=240)
inputs=[O/n for n in ['core.cpp','adapter.S','bridge.S']]+[D/'bank.cpp'];before={str(x):sha(x)for x in inputs}
for src in ['adapter.S','bridge.S']:run(cc+['-c',O/src,'-o',B/(src+'.o')],src+'.log');shutil.copyfile(B/(src+'.o'),O/(src+'.o'))
lock=open('/home/icasula/qemu-bank.lock','w');fcntl.flock(lock,fcntl.LOCK_EX)
for mode in ['coverage','production']:
 flags=['-DT2581_COVERAGE'] if mode=='coverage' else []
 run(cc+flags+['-c',O/'core.cpp','-o',B/(mode+'.o')],mode+'-compile.log');shutil.copyfile(B/(mode+'.o'),O/(mode+'.o'))
 run(cc+flags+[D/'bank.cpp',B/(mode+'.o'),B/'adapter.S.o',B/'bridge.S.o','-o',O/(mode+'.elf')],mode+'-link.log')
 run(['qemu-aarch64-static','-cpu','max',O/(mode+'.elf')],mode+'-qemu.log');print((O/(mode+'-qemu.log')).read_text(),flush=True)
assert before=={str(x):sha(x)for x in inputs}
(O/'result.json').write_text(json.dumps(dict(status='PASS',identity=identity,commands=commands,inputs_before=before,inputs_after=before,artifacts={p.name:sha(p)for p in O.iterdir()if p.is_file()}),indent=2))
