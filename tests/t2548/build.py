"""Linux clang -O2 bank using T1190 full-save replay and adapter."""
from pathlib import Path
import argparse,subprocess,re,json,hashlib,sys,fcntl
D=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out
sys.path.insert(0,str(D));from generate import adapt
rows=adapt(O)
B=Path('/tmp/me1-build/t2548');B.mkdir(parents=True,exist_ok=True)
base=Path('/mnt/v/masseffect/me1-sw2/out/t1117/inputs/f_replay.s').read_text();oldentry='L_fn_0x604f60_loc_0x605120';oldend='L_fn_0x604f60_loc_0x6053af'
left=base[:base.index('native_entry:')].replace('b '+oldentry,'adr x30,capture\nb _fn_0x1c49380').replace('b native_entry','adr x30,capture\nb _fn_0x1c49380_candidate')
right=base[base.index(oldend+':'):].replace(oldend+':','capture:').replace('movz x0,#0x53af\nmovk x0,#0x60,lsl #16','ldr x0,[sp,#128]')
asm=left+(O/'original.s').read_text()+(O/'candidate.s').read_text()+right+'\n.global _recomp_guest_context_v2\n_recomp_guest_context_v2:\nadrp x16,ctxptr\nldr x16,[x16,:lo12:ctxptr]\nret\n'
(O/'replay.S').write_text(asm)
targets=[int(x,16) for x in re.findall(r'ctx->r(?:ax|cx) = \(uint64_t\)\((0x[0-9a-f]+)ULL\)',(O/'historical.c').read_text())];assert len(targets)==63,len(targets)
# Include the final LEA RCX equality as well as all LEA RAX targets.
(O/'targets.h').write_text('static uint64_t targets[63]={'+','.join(hex(x)+'ULL' for x in targets)+'};\n')
expected={0,63,64}|{int(x,16) for x in re.findall(r'MOV EAX, (0x[0-9a-f]+)',(O/'original.s').read_text())}
with (O/'targets.h').open('a')as f:f.write('static const bool expected_outputs[65]={'+','.join('true' if x in expected else 'false' for x in range(65))+'};\n')
cc=['/usr/lib/llvm-19/bin/clang++','--target=aarch64-linux-gnu','--gcc-toolchain=/usr','-nostdinc++','-nostdlib++','-static','-O2','-fno-exceptions','-fno-rtti','-Werror','-Wall','-Wextra','-Wno-unused-label','-Wno-unused-function','-I'+str(O)]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=[O/'core.cpp',O/'adapter.S',O/'replay.S',O/'targets.h',D/'bank.cpp']
before={str(p):sha(p) for p in inputs}
commands=[]
def run(cmd,name):
 commands.append(list(map(str,cmd)))
 with (O/name).open('w')as f:subprocess.run(list(map(str,cmd)),check=True,stdout=f,stderr=subprocess.STDOUT)
for src,name,extra in [(O/'core.cpp','core.o',['-DT2548_COVERAGE']),(O/'adapter.S','adapter.o',[]),(O/'replay.S','replay.o',[])]:run(cc+extra+['-march=armv8.4-a','-c',src,'-o',B/name],name+'.log')
run(cc+[D/'bank.cpp',B/'core.o',B/'adapter.o',B/'replay.o','-o',O/'bank.elf'],'link.log')
# Preserve the tested objects and attest inputs before/after compilation.
import shutil
for name in ['core.o','adapter.o','replay.o']:shutil.copyfile(B/name,O/name)
assert before=={str(p):sha(p) for p in inputs}
(O/'compile.json').write_text(json.dumps(dict(commands=commands,inputs_before=before,inputs_after={str(p):sha(p) for p in inputs},objects={n:sha(O/n) for n in ['core.o','adapter.o','replay.o']}),indent=2))
run(cc+['-march=armv8.4-a','-c',O/'core.cpp','-o',B/'production.o'],'production.o.log')
shutil.copyfile(B/'production.o',O/'production.o')
run(cc+['-DT2548_NO_COVERAGE',D/'bank.cpp',B/'production.o',B/'adapter.o',B/'replay.o','-o',O/'production-bank.elf'],'production-link.log')
lock=open('/home/icasula/qemu-bank.lock','w');fcntl.flock(lock,fcntl.LOCK_EX)
logs=[]
for n,mode in enumerate([0,1,0]):
 name='qemu-'+str(n)+'-'+str(mode)+'.log';run(['qemu-aarch64-static','-cpu','max',O/'bank.elf',str(mode)],name);logs.append((O/name).read_text().strip())
run(['qemu-aarch64-static','-cpu','max',O/'production-bank.elf','1'],'production-qemu.log');logs.append((O/'production-qemu.log').read_text().strip())
assert len({x.split('digest=')[-1] for x in logs})==1
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
(O/'result.json').write_text(json.dumps(dict(status='PASS',compiler=subprocess.check_output([cc[0],'--version']).decode().splitlines()[0],commands=commands,logs=logs,artifacts={str(x.relative_to(O)):sha(x) for x in O.iterdir() if x.is_file()},limits=['QEMU sequential equivalence; no measured CPU improvement yet','Only the pinned complete leaf; corpus unchanged; not linked into NRO']),indent=2))
print('\n'.join(logs))
