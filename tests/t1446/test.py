from pathlib import Path
import subprocess,json,os,re,signal
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1446/tests';O.mkdir(parents=True,exist_ok=True)
results=[]
platforms= [('host','gcc',[]),('qemu','aarch64-linux-gnu-gcc',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'])]
if os.getenv('LIFT_TERMINAL_SANITIZE'):platforms=[('sanitized','gcc',[])]
for platform,cc,prefix in platforms:
 dest=O/platform;dest.mkdir(exist_ok=True)
 flags=['-std=gnu11','-g','-O2','-pthread','-D__SWITCH__','-DLIFT_TERMINAL_TEST','-I'+str(T/'mock'),'-I'+str(R/'runtime/switch/source')]
 if platform=='sanitized':flags+=['-fsanitize=address,undefined','-fno-omit-frame-pointer']
 objects=[]
 for name,path in [('core',R/'runtime/switch/source/lift_terminal_record.c'),('exit',R/'runtime/switch/source/lift_terminal_exit.c'),('paths',R/'runtime/switch/source/lift_log_paths.c'),('crash',R/'runtime/switch/source/crash_report.c'),('sdk_break',T/'sdk_break.c'),('fixture',T/'fixture.c')]:
  obj=dest/(name+'.o');cmd=[cc,*flags,*(['-O0'] if name=='fixture' else []),'-c',str(path),'-o',str(obj)]
  p=subprocess.run(cmd,capture_output=True,text=True);(dest/(name+'.build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(platform,name,p.stderr)
  objects.append(str(obj))
 exe=dest/'fixture';cmd=[cc,'-pthread',*(['-fsanitize=address,undefined'] if platform=='sanitized' else []),*objects,'-Wl,--wrap=abort,--wrap=exit,--wrap=_exit,--wrap=svcBreak,--wrap=open,--wrap=fopen,--wrap=freopen','-o',str(exe)]
 p=subprocess.run(cmd,capture_output=True,text=True);assert not p.returncode,p.stderr
 for mode,status in [('normal',0),('exit',43),('_exit',44),('abort',-signal.SIGABRT),('cpu',86),('break',0)]:
  log=dest/(mode+'.log')
  if log.exists():log.unlink()
  p=subprocess.run([*prefix,str(exe),str(log),mode],capture_output=True,text=True,timeout=30)
  (dest/(mode+'.stderr')).write_text(p.stderr)
  assert p.returncode==status,(platform,mode,p.returncode,p.stderr)
  lines=log.read_text().splitlines();assert lines and all(x.startswith('TERMINAL schema=1 build=base122-test124 run=fixture ') for x in lines)
  events=[re.search(r' event=(\S+)',x)[1] for x in lines]
  if mode=='normal':
   assert log.stat().st_size>256*1024 and events[-1]=='main_return'
   assert events.count('heartbeat')>=3 and events.index('after_truncation')>events.index('PROFILE_TRUNCATED_fixture')
   assert events.count('save_dialog_enter')==601 and events.count('save_dialog_leave')==601
   assert 'ordinary_call' not in events and 'recursive' not in events
   assert events.count('stderr_critical')==1
   assert 'savedata_open_enter' in events and 'savedata_open_leave' in events
   seqs=[int(re.search(r' seq=(\d+)',x)[1]) for x in lines];assert len(set(seqs))==len(seqs)
   for slot in range(4,8):
    rows=[x for x in lines if f' slot={slot} ' in x];assert len(rows)==301
    assert all(f' generation={slot+100} ' in x for x in rows)
    assert all(f'caller=0x{0xabc000+slot:016x}' in x for x in rows)
   assert any('reentries=1 ' in x for x in lines) and any('short_writes=1 ' in x for x in lines)
   fast=next(x for x in lines if 'event=fast_metadata ' in x);assert 'site=0x0000000000000333' in fast and 'result=0x0000000000000666' in fast and 'returned=1' in fast
   assert all('process_available=' not in x for x in lines)
   assert any('heap_region_size_bytes=536870912' in x and 'process_used_bytes=9592537088' in x and 'gpu_cpu_cached=1' in x for x in lines)
  if mode in ('exit','_exit'):assert mode in events
  if mode=='abort':assert 'abort' in events and 'abort_context' in events and 'existing_abnormal_capture' in events and (dest/(mode+'.log.old')).stat().st_size>0
  if mode=='cpu':assert 'cpu_exception' in events and any('pc=0x0000000000001234' in x and 'far=0x0000000000009abc' in x and 'esr=0x0000000000000def' in x for x in lines) and 'LIFT_CRASH' in (dest/(mode+'.log.old')).read_text()
  if mode=='break':assert 'svcBreak' in events
  results.append({'platform':platform,'mode':mode,'exit_status':p.returncode,'records':len(lines),'bytes':log.stat().st_size,'status':'PASS'})
  print(platform,mode,'PASS',flush=True)
(O/('sanitized-result.json' if os.getenv('LIFT_TERMINAL_SANITIZE') else 'result.json')).write_text(json.dumps(results,indent=2)+'\n')
