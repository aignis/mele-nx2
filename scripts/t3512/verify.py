from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3512';T=Path('/tmp/me1-build/t3512');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
T.mkdir(parents=True,exist_ok=True)
cmd=json.loads((R/'out/t2856/control.json').read_text())['command'];runs={}
for mode in ['control','candidate']:
 c=[str(W/'scripts/t3512/fixture.c') if x.endswith('/t2856/runtime-fixture.c') else str(O/'sw_libc_shims.o') if x.endswith('/t2592-thor-01/sw_libc_shims.o') and mode=='candidate' else x for x in cmd];c[c.index('-o')+1]=str(T/(mode+'-abi'));c.insert(1,str(W/'scripts/t3512/abi.S'))
 p=subprocess.run(c,capture_output=True);(O/(mode+'-abi-build.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
 q=subprocess.run(['qemu-aarch64-static','-cpu','max',str(T/(mode+'-abi'))],capture_output=True,timeout=120);(O/(mode+'-abi-qemu.log')).write_bytes(q.stdout+q.stderr);assert q.returncode==0,(mode,q.returncode,q.stderr[-1500:]);runs[mode]=dict(rc=q.returncode,output_sha256=hashlib.sha256(q.stdout+q.stderr).hexdigest(),binary_sha256=sha(T/(mode+'-abi')));print(mode,q.stdout[-400:],flush=True)
assert runs['control']['output_sha256']==runs['candidate']['output_sha256']
(O/'abi-equivalence.json').write_text(json.dumps(dict(status='PASS_IDENTICAL_EXECUTED_ABI_CONTRACTS',runs=runs,fixture_sha256=sha(W/'scripts/t3512/fixture.c'),abi_sha256=sha(W/'scripts/t3512/abi.S'),coverage=['30400 paired invocations per binary','wcslen/strcasecmp/strrchr duplicate priority','savedata preamble effects','unknown operation fallback','results and guest memory digest','8-thread isolation','qsort and cache callback reentry','callee-saved GPR19?28 SIMD8?15 on every invoke']),indent=2));print('ABI_EQUIVALENCE_PASS',flush=True)
