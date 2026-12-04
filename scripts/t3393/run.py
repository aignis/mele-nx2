"""Bounded sequential IME gate: fresh accepted seed, cooperative control first; candidate only after real IME marker."""
import os,time,signal,subprocess,json,hashlib,shutil,uuid,sys
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3393';seed=R/'out/t1966-thor-1g-continuation/seed';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
seed_hash={str(p.relative_to(seed)):sha(p)for p in seed.rglob('*')if p.is_file()};assert any('M1.John00@01/'in p for p in seed_hash) and any('M1.John00@AutoSave/'in p for p in seed_hash)
script='+'.join(f'{3+5*i}-{3+5*i+0.3:g}:0x4000'for i in range(120));assert 3+5*119+.3<=600
build=json.loads((O/'build.json').read_text());deadline=time.monotonic()+3600;results=[]
for label,park in [('control','0'),('candidate','1')]:
 if label=='candidate'and results[0]['status']!='PASS_IME':break
 m=json.loads((O/(label+'-manifest.json')).read_text());exe=Path(m['binary']['path']);assert sha(exe)==m['binary']['sha256']
 run=Path('/data/local/tmp/me1-t1943-'+uuid.uuid4().hex);run.mkdir(parents=True);shutil.copytree(seed,run/'savedata');assert not list(run.rglob('*claimed*'))
 assert {str(p.relative_to(run/'savedata')):sha(p)for p in(run/'savedata').rglob('*')if p.is_file()}==seed_hash
 env={k:v for k,v in os.environ.items()if not k.startswith('ME1_')};env.update(ME1_ENTRY='0x80',ME1_GUEST_IMAGE=str(R/'out/wt-yield/out/lift/guest_image.bin'),ME1_NATIVE_THREADS='0',ME1_YIELD_QUOTA='4096',ME1_HLE_LIMIT='0',ME1_STOP_AT_PLACEHOLDER='1',ME1_HEAP_ALLOC='1',ME1_RENDER_STATS='0',ME1_FAST_HLE='1',ME1_FAST_TIER2='1',ME1_COOP_SEMA_PARK=park,ME1_T1943_RUN_ROOT=str(run),ME1_T1948_RET_PC=m['ret_probe']['host_pc'],ME1_T1957_SITES=','.join(x['host_pc']+':'+x['original']+':'+x['guest_pc']for x in m['application_probes']+m['task_probes']),ME1_PAD_SCRIPT=script)
 assert 'ME1_SAMPLE_MS'not in env
 cmd=['qemu-aarch64-static','-cpu','max',str(exe)];logpath=O/(label+'-ime.log');start=time.monotonic();f=logpath.open('w');p=subprocess.Popen(cmd,cwd=run,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 state=dict(task='T3393',label=label,pid=p.pid,run=str(run),elf=m['binary'],environment={k:v for k,v in env.items()if k.startswith('ME1_')},seed=seed_hash,command=cmd,status='RUNNING',budget_seconds_remaining=deadline-start,preflight='recipe syntax and seed hashes verified; runtime acceptance pending');save(O/(label+'-running.json'),state);print('RUNNING',label,p.pid,flush=True)
 status=None;offset=0;tail='';identities=[];pad_edges=0;guest_entered=False;last_print=0
 while time.monotonic()<deadline:
  with logpath.open(errors='replace')as reader:reader.seek(offset);chunk=reader.read();offset=reader.tell()
  text=tail+chunk;lines=text.split('\n');tail=lines.pop()
  for line in lines:
   if 'T1948_IDENTITY'in line:identities.append(line)
   if 'PAD_SCRIPT t='in line:pad_edges+=1
   if 'HOST_ENTRY _fn_0x80'in line:guest_entered=True
   if 'IME_NAME opened'in line:status='PASS_IME';state['ime_marker']=line
   if any(x in line for x in ['HOST_BLOCK_FAULT','HOST_INDIRECT_UNMAPPED','T1935_FATAL','qemu: uncaught target signal']):status='FAIL_RUNTIME';state['failure']=line
  if status or p.poll()is not None:break
  if time.monotonic()-last_print>=60:print('PROGRESS',label,'seconds',round(time.monotonic()-start),'pad_edges',pad_edges,'identity',identities[-1:] or None,flush=True);last_print=time.monotonic()
  time.sleep(2)
 if status is None:status='TIME_LIMIT_NO_IME'if p.poll()is None else 'EXIT_WITHOUT_IME'
 if p.poll()is None:
  os.killpg(p.pid,signal.SIGINT)
  try:p.wait(timeout=10)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
 f.close();assert sha(exe)==m['binary']['sha256'];state.update(status=status,seconds=time.monotonic()-start,returncode=p.returncode,guest_entered=guest_entered,pad_edges=pad_edges,identities=identities,log_sha256=sha(logpath),preflight_accepted=guest_entered);save(O/(label+'-result.json'),state);results.append(state);print('RESULT',label,status,'seconds',state['seconds'],flush=True)
 if status=='PASS_IME':assert guest_entered and pad_edges>0
save(O/'ime-result.json',dict(task='T3393',status='PASS_CONTROL_AND_CANDIDATE_IME'if len(results)==2 and all(r['status']=='PASS_IME'for r in results)else 'BLOCKED_IME_GATE',runs=results,runtime_corpus_delta_unchanged=True,nro_modified=False,cooperative_mode='ME1_NATIVE_THREADS=0; both frozen host thread compiles permit cooperative fibers; no forced native build',limit='One shared 60-minute deadline; candidate never runs without control PASS_IME'))
