from pathlib import Path
import subprocess,os,json,re
R=Path(__file__).resolve().parents[2];T=R/'tests/t1472';O=R/'out/t1472';O.mkdir(exist_ok=True,parents=True)
results=[]
for platform,cc,prefix,extra in [('host','gcc',[],[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'],[]),('sanitized','gcc',[],['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
 d=O/platform;d.mkdir(exist_ok=True)
 flags=['-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-D__SWITCH__','-I'+str(R/'tests/t1446/mock'),'-I'+str(R/'runtime/switch/source'),'-I'+str(R/'runtime/bare'),'-I/home/icasula/e2-t72-all-in-one/out/codex-imports/final',*extra]
 cmd=[cc,*flags,str(T/'fixture.c'),str(T/'sdk.c'),str(R/'runtime/switch/source/lift_terminal_record.c'),str(R/'runtime/switch/source/lift_terminal_exit.c'),str(R/'runtime/switch/source/lift_dispatch.c'),'-Wl,--gc-sections','-Wl,--wrap=_exit','-Wl,--wrap=exit','-o',str(d/'fixture')]
 p=subprocess.run(cmd,capture_output=True,text=True);(d/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 for mode in range(5):
  log=d/f'{mode}.log';log.unlink(missing_ok=True);env=dict(os.environ)
  if mode==1:env['FAIL_CREATE']='1'
  if mode==2:env['FAIL_START']='1'
  p=subprocess.run([*prefix,str(d/'fixture'),str(log),str(mode)],capture_output=True,text=True,env=env,timeout=20)
  (d/f'{mode}.stderr').write_text(p.stderr);assert p.returncode==(40 if mode==4 else 0),(platform,mode,p.returncode,p.stderr)
  rows=log.read_text().splitlines();events=[re.search(r' event=(\S+)',x)[1] for x in rows]
  assert all(' truncated=0 ' in x and ' io_errors=0 ' in x for x in rows)
  if mode<3:
   assert 'heartbeat_create' in events and 'heartbeat_thread_start' in events
   assert events.count('heartbeat')>=(2 if mode==0 else 1)
   assert ('continuity' if mode==0 else 'recovered') in events
   if mode==1:assert 'a=0x0000000000000559' in rows[1] and events.count('heartbeat_thread_start')==1
   if mode==2:assert 'heartbeat_close_unstarted' in events and any('a=0x000000000000e401' in x for x in rows)
  else:
   targets=[x for x in rows if ' event=indirect_unmapped ' in x]
   assert len(targets)==(1 if mode==4 else 2)
   for x in targets:
    if 'target=0xfedcba9876543201' in x:assert 'origin=0xabcdef0123456789' in x and 'origin_valid=1' in x and 'last_shim=thread_one ' in x
    else:assert 'target=0xfedcba9876543202' in x and 'origin_valid=0' in x and 'origin=0x0000000000000000' in x and 'last_shim=thread_two ' in x
    assert 'global_last_shim=other_thread_global' in x
   if mode==3:assert events.count('indirect_return_zero')==2 and 'continuity' in events and '_exit' not in events
   else:assert 'indirect_return_zero' not in events and 'placeholder_exit_requested' in events and '_exit' in events
  results.append(dict(platform=platform,mode=mode,records=len(rows),status='PASS'))
 print(platform,'5 lifecycle/dispatch cases PASS',flush=True)
(O/'result.json').write_text(json.dumps(dict(status='PASS',cases=results),indent=2)+'\n')
