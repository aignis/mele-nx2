from pathlib import Path
import sys,argparse,subprocess,json,hashlib,shutil,fcntl
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out
sys.path.insert(0,str(D));from generate import generate;generate(O)
from assembly import generate;generate(O)
B=Path('/tmp/me1-build/t2581');B.mkdir(parents=True,exist_ok=True)
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2','-fno-exceptions','-fno-rtti','-Werror','-Wall','-Wextra','-Wno-unused-label','-Wno-unused-function','-march=armv8.4-a','-I'+str(O)]
commands=[];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd,name):
 commands.append(list(map(str,cmd)))
 with (O/name).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT,timeout=240)
identity=json.loads((O/'source.json').read_text());W=D.parents[1]
for row in identity['sources']:
 blob=subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git','show',identity['commit']+':'+row['path']],cwd=W);assert hashlib.sha256(blob).hexdigest()==sha(W/row['path'])==row['sha256']
inputs=[O/n for n in ['core.cpp','adapter.S','bridge.S','dispatch_guest.S','guest_context_asm.h']]+[D/'bank.cpp'];before={str(p):sha(p)for p in inputs}
for src in ['adapter.S','bridge.S','dispatch_guest.S']:
 run(cc+['-c',O/src,'-o',B/(src+'.o')],src+'.log');shutil.copyfile(B/(src+'.o'),O/(src+'.o'))
for mode in ['coverage','production']:
 run(cc+(['-DT2581_COVERAGE']if mode=='coverage'else [])+['-c',O/'core.cpp','-o',B/(mode+'.o')],mode+'.log');shutil.copyfile(B/(mode+'.o'),O/(mode+'.o'))
 run(cc+(['-DT2581_COVERAGE']if mode=='coverage'else [])+[D/'bank.cpp',B/(mode+'.o')]+[B/(s+'.o') for s in ['adapter.S','bridge.S','dispatch_guest.S']]+['-o',O/(mode+'.elf')],mode+'-link.log')
 lock=open('/home/icasula/qemu-bank.lock','w');fcntl.flock(lock,fcntl.LOCK_EX)
 run(['qemu-aarch64-static','-cpu','max',O/(mode+'.elf')],mode+'-qemu.log');fcntl.flock(lock,fcntl.LOCK_UN);print((O/(mode+'-qemu.log')).read_text(),flush=True)
assert before=={str(p):sha(p)for p in inputs}
(O/'result.json').write_text(json.dumps(dict(status='PASS',identity=identity,commands=commands,inputs_before=before,inputs_after=before,artifacts={p.name:sha(p)for p in O.iterdir()if p.is_file()}),indent=2))
