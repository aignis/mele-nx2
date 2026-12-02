"""Run from WSL/Linux. No NRO, device access or hardware measurements."""
from pathlib import Path
import json,subprocess,time,argparse
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args()
root=Path(__file__).resolve().parents[2];out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
build=Path('/tmp/me1-build/t2125');build.mkdir(parents=True,exist_ok=True)
commands=[]
def run(cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=30);commands.append(dict(command=list(map(str,cmd)),rc=r.returncode,stdout=r.stdout,stderr=r.stderr));assert r.returncode==0,commands[-1]
run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pthread','-I'+str(root/'scripts/t2125/stub'),root/'scripts/t2125/test.c','-o',build/'test'])
rows=[]
for mode in ['startup','sd','mount','open','console','query','stdio_lock','flush','sync','cleanup','service_cleanup','normal','init_error','bootstrap_error']:
 start=time.monotonic();r=subprocess.run([str(build/'test'),mode],capture_output=True,text=True,timeout=2);elapsed=time.monotonic()-start
 expected=0 if mode in ['normal','init_error','bootstrap_error'] else 124
 assert r.returncode==expected,(mode,r.returncode,r.stderr)
 if expected==124: assert 'WATCHDOG_EXIT' in r.stderr
 if mode.endswith('error'):assert 'ERROR stage=' in r.stderr
 rows.append(dict(mode=mode,rc=r.returncode,seconds=elapsed,stderr=r.stderr))
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-std=gnu11','-O2','-Wall','-Wextra','-Werror','-D__SWITCH__','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/portlibs/switch2/include','-fsyntax-only',root/'probe/sparse/source/main.c'])
result=dict(task='T2125',status='PASS',cases=rows,commands=commands,scale='45s watchdog sleep mapped to100ms in syscall mock; wrapper control flow unchanged',limits='Host simulated blocking, not physical hardware timing. No NRO/FTP. Watchdog never calls stdio and remains armed until svcExitProcess.')
(out/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS14 startup/query/cleanup/error scenarios; Switch syntax PASS')
