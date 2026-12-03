from pathlib import Path
import subprocess,shutil,json,hashlib,time,datetime
r=Path('/mnt/v/masseffect/me1-sw2/out/t2477/bank');b=Path('/tmp/me1-build/t2477-semaphore-bank');b.mkdir(parents=True,exist_ok=True)
assert all(shutil.disk_usage(p).free>=40*1024**3 for p in ['/mnt/c','/mnt/v','/'])
results=[]
for san in ['plain','asan-ubsan','tsan']:
 for mode in ['baseline','candidate']:
  flags=['-std=c11','-O1','-g','-pthread','-fno-omit-frame-pointer']
  if mode=='candidate':flags+=['-DPER_OBJECT']
  if san=='asan-ubsan':flags+=['-fsanitize=address,undefined','-fno-pie','-no-pie']
  if san=='tsan':flags+=['-fsanitize=thread','-fno-pie','-no-pie']
  exe=b/(mode+'-'+san);cmd=['gcc',*flags,str(r/'bank.c'),'-o',str(exe)];start=time.monotonic();c=subprocess.run(cmd,capture_output=True,text=True);(r/(mode+'-'+san+'.compile.log')).write_text(c.stdout+c.stderr)
  record={'mode':mode,'sanitizer':san,'compile_command':cmd,'compile_exit':c.returncode}
  if c.returncode==0:
   run=subprocess.run(['timeout','35s',str(exe)],capture_output=True,text=True);record.update(exit=run.returncode,seconds=time.monotonic()-start);(r/(mode+'-'+san+'.run.log')).write_text(run.stdout+run.stderr)
   if run.returncode==0:record['result']=json.loads(run.stdout)
  results.append(record);(r/'runs.json').write_text(json.dumps(results,indent=2));print(mode,san,record.get('exit',c.returncode),flush=True)
  if san=='plain' and record.get('exit',1):raise SystemExit('Plain bank failed; inspect log before broader runs')
(r/'build-environment.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'free_bytes':{p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},'compiler':subprocess.check_output(['gcc','--version']).decode().splitlines()[0],'artifacts':str(b),'source_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in r.glob('*') if p.suffix in ['.h','.c','.inc','.py']}},indent=2))
