"""Compile one isolated effective F4 unit; check all frozen receipt inputs."""
from pathlib import Path
import subprocess,json,hashlib,sys,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3512';T=Path('/tmp/me1-build/t3512');O.mkdir(exist_ok=True);T.mkdir(parents=True,exist_ok=True)
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=json.loads((R/'out/t2592-thor-01/sw_libc_shims.receipt.json').read_text())
assert all(shutil.disk_usage(p).free>40e9 for p in ['/mnt/c','/mnt/v','/tmp'])
for x in j['sources']+j['headers']:
 assert h(x['local_path'])==x['sha256_after'],x['local_path']
 if x['origin']=='git':assert hashlib.sha256(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']],cwd=W)).hexdigest()==x['sha256_after']
src=W/'scripts/t3512/f4_libc.c';commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e1/t3512-hle-switch'],cwd=W,text=True).strip()
assert src.read_bytes()==subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',commit+':scripts/t3512/f4_libc.c'],cwd=W)
assert h(j['toolchain']['compiler_realpath'])==j['toolchain']['compiler_sha256']
cmd=j['command'][:];obj=T/'sw_libc_shims.o';dep=T/'sw_libc_shims.d';cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
before={x['local_path']:h(x['local_path']) for x in j['headers']};before[str(src)]=h(src)
p=subprocess.run(cmd,capture_output=True);(O/'compile.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,(p.returncode,p.stderr[-3000:])
assert all(h(k)==v for k,v in before.items())
shutil.copyfile(obj,O/obj.name)
receipt=dict(task='T3512',commit=commit,source_path='scripts/t3512/f4_libc.c',source_sha256=h(src),command=cmd,inputs=before,headers_receipt_sha256=h(R/'out/t2592-thor-01/sw_libc_shims.receipt.json'),object_sha256=h(obj),toolchain=j['toolchain'],scope='Only effective F4 libc unit; inherited headers individually checked against original Git blobs; no Switch build')
(O/'build.json').write_text(json.dumps(receipt,indent=2));print('ONE_OBJECT_BUILD_PASS',h(obj),flush=True)
# Existing full-runtime contract covers results, guest memory, nested callback and locks.
cmd=json.loads((R/'out/t2856/control.json').read_text())['command'];fixture=R/'out/t2862/runtime-fixture.c';old=str(R/'out/t2592-thor-01/sw_libc_shims.o');runs={}
for mode in ['control','candidate']:
 c=[str(fixture) if x.endswith('/t2856/runtime-fixture.c') else str(obj) if x==old and mode=='candidate' else x for x in cmd];c[c.index('-o')+1]=str(T/mode)
 p=subprocess.run(c,capture_output=True);(O/(mode+'-build.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
 q=subprocess.run(['qemu-aarch64-static','-cpu','max',str(T/mode)],capture_output=True,timeout=120);(O/(mode+'-qemu.log')).write_bytes(q.stdout+q.stderr);runs[mode]=dict(rc=q.returncode,output_sha256=hashlib.sha256(q.stdout+q.stderr).hexdigest(),binary_sha256=h(T/mode));print(mode,q.returncode,q.stdout[-300:],flush=True)
 assert q.returncode==0
assert runs['control']['output_sha256']==runs['candidate']['output_sha256']
(O/'equivalence.json').write_text(json.dumps(dict(status='PASS_IDENTICAL_FULL_RUNTIME_QEMU',runs=runs,fixture_sha256=h(fixture)),indent=2));print('EQUIVALENCE_PASS',flush=True)
