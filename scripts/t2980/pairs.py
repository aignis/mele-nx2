"""Eight alternating Thor pairs, gated on actual T2893/T2898 candidate equivalence."""
from pathlib import Path
import argparse,subprocess,json,hashlib,time,datetime,re,threading,statistics,math,shlex
CLOCKS='for p in /sys/devices/system/cpu/cpufreq/policy*; do echo CPU:$p; cat $p/scaling_cur_freq; done; for p in /sys/class/thermal/thermal_zone*; do echo THERMAL:$p; cat $p/temp; done'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def spread(v):
 m=statistics.mean(v);med=statistics.median(v);sd=statistics.stdev(v)
 return dict(values=v,mean=m,median=med,sd=sd,cv_percent=100*sd/m,mad=statistics.median(abs(x-med)for x in v),minimum=min(v),maximum=max(v))
def gate(m):
 r=json.loads(Path(m['receipt']).read_text());q=json.loads(Path(m['quota_receipt']).read_text())
 assert sha(Path(m['quota_receipt']))==m['quota_receipt_sha256']
 assert q['task']=='T2958' and q['status'].startswith('PASS') and q['budget_interface']
 assert q['adapter_commit']==r['adapter_commit'] and r['adapter_commit']
 for mode in ('instruction','block'):
  assert sha(Path(m[mode]['binary']))==m[mode]['binary_sha256']==r['binaries'][mode]['binary_sha256']
 assert r['qemu'][0]['checksum']==r['qemu'][1]['checksum']
 return r,q

def evaluate(rows):
 assert len(rows)==16
 modes={k:spread([r['timing']['ns_per_traversal'] for r in rows if r['mode']==k]) for k in ('instruction','block')}
 pairs=[100*(rows[i+1]['timing']['ns_per_traversal']/rows[i]['timing']['ns_per_traversal']-1)for i in range(0,16,2)]
 avg=statistics.mean(pairs);sd=statistics.stdev(pairs);ci=[avg-2.3646242516*sd/math.sqrt(8),avg+2.3646242516*sd/math.sqrt(8)]
 return dict(mode_labels={'instruction':'F4/T2592 corpus prefix','block':'T2915 corrected quota'},modes=modes,paired_percent=pairs,paired_mean_percent=avg,paired_sd_points=sd,paired_95CI_percent=ci,scope='Thor microbenchmark startup prefix 0x80->0x20 wall time; DVFS observed, no fixed clocks. Not whole-game, CP, GPU or physical Switch performance. Two clock reads per traversal included.')
def main():
 p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args();m=json.loads(a.manifest.read_text());gate(m)
 if not a.execute:print('PASS_HASH_AND_EQUIVALENCE_PREFLIGHT_ONLY');return
 out=Path(m['output']);assert not out.exists();out.mkdir(parents=True);adb=m['adb'];serial=m['serial'];rows=[]
 def call(args,timeout=240):
  r=subprocess.run([adb,'-s',serial,*args],capture_output=True,text=True,timeout=timeout)
  with (out/'adb.jsonl').open('a')as f:f.write(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),args=args,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))+'\n')
  assert r.returncode==0,(args,r.stderr,r.stdout);return r.stdout
 shell=lambda s:call(['shell',s])
 # Historical chain forbids overlapping guest runs. Never terminate unrelated work.
 assert not shell('ps -A | grep -E "thor.elf|lift-host|pad-input|pad-absent|simpleperf|t2901-" || true').strip()
 remote='/data/local/tmp/me1-t2901-'+str(time.time_ns());shell('mkdir '+shlex.quote(remote))
 call(['push',m['guest_image'],remote+'/guest_image.bin']);assert shell('sha256sum '+remote+'/guest_image.bin').split()[0]==m['guest_image_sha256']
 for mode in ('instruction','block'):
  target=remote+'/t2901-'+mode;call(['push',m[mode]['binary'],target]);shell('chmod 755 '+target);assert shell('sha256sum '+target).split()[0]==m[mode]['binary_sha256']
 for leg in range(16):
  mode='instruction' if leg%2==0 else 'block';d=out/f'{leg:02d}-{mode}';d.mkdir();clocks=[];clock_errors=[];stop=threading.Event()
  def sample():
   try:
    while not stop.is_set():
     clocks.append(dict(monotonic=time.monotonic(),observed=shell(CLOCKS)));stop.wait(2)
   except Exception as e:clock_errors.append(repr(e))
  # Same stabilization as T2864; observations only, no governor or clock writes.
  shell(CLOCKS);time.sleep(m['stabilize_seconds']);sampler=threading.Thread(target=sample);sampler.start()
  command='ME1_GUEST_IMAGE='+remote+'/guest_image.bin ME1_GFX_DIAG=0 ME1_BRIDGE_DIAG=0 ME1_TIMING_REPEATS='+str(m['repetitions'])+' taskset '+m['cpu_mask']+' '+remote+'/t2901-'+mode
  try:text=shell(command)
  finally:stop.set();sampler.join()
  assert not clock_errors,clock_errors
  clocks.append(dict(monotonic=time.monotonic(),observed=shell(CLOCKS)))
  (d/'stdout').write_text(text);(d/'clocks.jsonl').write_text(''.join(json.dumps(x)+'\n'for x in clocks));assert clocks
  timings=[json.loads(l)for l in text.splitlines()if l.startswith('{')];assert len(timings)==1;t=timings[0];assert t['diagnostics'] is False and t['traversals']==m['repetitions'];assert 'PASS prefix=80->20 registrations=2 callbacks=0' in text
  if rows:assert t['checksum']==rows[0]['timing']['checksum']
  frequency={}
  for obs in clocks:
   for path,value in re.findall(r'CPU:([^\n]+)\s*\n(\d+)',obs['observed']):frequency.setdefault(path,[]).append(int(value))
  assert frequency,'CPU frequency observations unavailable'
  rows.append(dict(frequency_khz={k:dict(minimum=min(v),maximum=max(v),samples=len(v))for k,v in frequency.items()},leg=leg,mode=mode,timing=t,clocks_sha256=sha(d/'clocks.jsonl'),binary_sha256=m[mode]['binary_sha256']));(out/'windows.json').write_text(json.dumps(rows,indent=2)+'\n')
 (out/'evaluation.json').write_text(json.dumps(evaluate(rows),indent=2)+'\n');print(json.dumps(evaluate(rows),indent=2))
if __name__=='__main__':main()
