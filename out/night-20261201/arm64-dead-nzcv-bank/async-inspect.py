from pathlib import Path
import subprocess,json,hashlib,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/arm64-dead-nzcv-bank';E=O/'async-evidence';repo='/home/icasula/e1-spin-fastpath/src';commit='dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707'
files=['runtime/switch/source/'+n for n in ['runtime_lift.c','lift_cpu_fault.c','crash_report.c','lift_threads.c','lift_profile_integration.c','lift_terminal_record.c']]+['runtime/bare/'+n for n in ['threads.S','guest_context.S','guest_context.c','guest_context.h']]
rows=[]
for f in files:
 p=subprocess.run(['git','-C',repo,'show',commit+':'+f],capture_output=True)
 if p.returncode:continue
 dest=E/Path(f).name;dest.write_bytes(p.stdout);rows.append(dict(path=f,commit=commit,sha256=hashlib.sha256(p.stdout).hexdigest(),snapshot=str(dest)))
(E/'source-identities.json').write_text(json.dumps(rows,indent=2))
pattern=re.compile(r'Exception|exception|pstate|PSTATE|nzcv|NZCV|signal|ThreadContext|GetThreadContext|SetThreadContext|SuspendThread|ResumeThread|sigaction|callback|preempt|profiler|__libnx_exception|\bsvc\w+',re.I)
for p in E.iterdir():
 if p.suffix not in ['.c','.h','.S']:continue
 hits=[f'{i+1}: {s.strip()}' for i,s in enumerate(p.read_text().splitlines()) if pattern.search(s)]
 print(p.name+':\n'+'\n'.join(hits[:65]))
