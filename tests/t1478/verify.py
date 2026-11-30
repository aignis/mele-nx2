from pathlib import Path
import subprocess,signal,json,re
R=Path(__file__).resolve().parents[2];T=R/'tests/t1478';O=R/'out/t1478';O.mkdir(exist_ok=True,parents=True)
results=[]
for platform,cc,prefix in [('host','gcc',[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'])]:
 d=O/platform;d.mkdir(exist_ok=True)
 cmd=[cc,'-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-D__SWITCH__','-I'+str(R/'tests/t1446/mock'),'-I'+str(R/'runtime/switch/source'),'-I'+str(R/'runtime/bare'),'-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final',str(T/'permission_fixture.c'),str(R/'tests/t1472/sdk.c'),str(R/'runtime/switch/source/lift_terminal_record.c'),str(R/'runtime/switch/source/lift_terminal_exit.c'),str(R/'runtime/switch/source/lift_dispatch.c'),'-Wl,--gc-sections','-Wl,--wrap=_exit','-Wl,--wrap=exit','-o',str(d/'fixture')]
 p=subprocess.run(cmd,capture_output=True,text=True);(d/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for mode in range(4):
  log=d/f'{mode}.log';log.unlink(missing_ok=True)
  p=subprocess.run([*prefix,str(d/'fixture'),str(log),str(mode)],capture_output=True,text=True,timeout=20)
  (d/f'{mode}.stderr').write_text(p.stderr)
  assert p.returncode==(-signal.SIGSEGV if mode in [1,2] else 0),(platform,mode,p.returncode,p.stderr)
  rows=log.read_text().splitlines();events=[re.search(r' event=(\S+)',x)[1] for x in rows]
  if mode in [1,2]:assert events==['sink_open']
  else:
   assert 'indirect_unmapped' in events and 'indirect_return_zero' in events
   assert any(('origin=0xabcdef0123456789' if mode==0 else 'origin_valid=0') in x for x in rows)
  results.append(dict(platform=platform,mode=mode,observed_returncode=p.returncode,expectation='permission safety counterexample' if mode in [1,2] else 'valid or overflow-rejected path',status='PASS'))
 print(platform,'4 validation counterexample cases PASS',flush=True)
(O/'result.json').write_text(json.dumps(dict(status='PASS',optional_enabled=False,cases=results),indent=2)+'\n')
