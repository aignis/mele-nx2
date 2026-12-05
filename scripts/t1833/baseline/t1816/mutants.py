"""Reject targeted mutations using the actual paired/selector bank commands."""
from pathlib import Path
import subprocess,json,resource,hashlib
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
H=Path(__file__).resolve().parent;B=Path('/tmp/me1-build/t1816');O=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/fast-memcmp');paired=json.loads((O/'paired-command.json').read_text());selector=json.loads((O/'selector-results.json').read_text())['command'];results=[]
fast=Path('/home/icasula/e2-t1173-hle-indexed/runtime/switch/source/lift_fast_libc.c');tramp=Path('/home/icasula/e1-t1446-terminal-runtime/runtime/switch/source/sw_trampoline.S');dispatch=H/'candidate-lift_dispatch.c';fixture=H/'paired-fixture.c'
cases=[('sign-extension',fast,fast.read_text().replace('return (uint64_t)((int)g[a+i]-(int)g[b+i]);','return (uint32_t)((int)g[a+i]-(int)g[b+i]);'),paired),('bounds',fast,fast.read_text().replace('if (!fast_gok(a,n) || !fast_gok(b,n)) return 0;','/* mutant omits bounds */'),paired),('nzcv',tramp,tramp.read_text().replace('    msr nzcv, x16','    msr nzcv, xzr'),paired),('memcmp-tag',fixture,fixture.read_text().replace('lift_fast_tbl[0]=(uintptr_t)lift_fast_memcmp;','lift_fast_tbl[0]=(uintptr_t)lift_fast_memcmp|1;'),paired),('enable-all-tier2',dispatch,dispatch.read_text().replace("int tier2=tier2_env && tier2_env[0]=='1' && !tier2_env[1];","int tier2=1;"),selector)]
for name,source,text,cmd in cases:
 assert text!=source.read_text();p=B/(name+source.suffix);p.write_text(text);exe=B/('mutant-'+name);cmd=[str(p) if x==str(source) else str(exe) if x==cmd[-1] else x for x in cmd]
 r=subprocess.run(cmd,capture_output=True,text=True);(O/(name+'-build.log')).write_text(r.stdout+r.stderr);assert r.returncode==0,(name,r.stderr[-1000:])
 r=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=60);(O/(name+'.log')).write_text(r.stdout+r.stderr);assert r.returncode!=0,name
 results.append(dict(name=name,returncode=r.returncode,mutant_sha256=hashlib.sha256(text.encode()).hexdigest(),rejected=True));print('REJECTED',name,r.returncode,flush=True)
(O/'mutant-results.json').write_text(json.dumps(results,indent=2)+'\n')
