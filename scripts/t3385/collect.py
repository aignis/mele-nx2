from pathlib import Path
import json,hashlib,time,sys,statistics as st,subprocess,re,gzip
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3359';D=R/'out/t3385';D.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
while True:
 w=json.loads((O/'windows.json').read_text());print('VALID_PAIRS',len(w)//2,'WINDOWS',len(w),flush=True)
 if len(w)==16 or (O/'pairs-status.json').exists() or '--wait'not in sys.argv:break
 time.sleep(45)
q={};envs=[]
for n in ['game-qemu','control-game-qemu']:
 p=O/(n+'.json');x=json.loads(p.read_text());log=O/(n+'.log');text=log.read_text(errors='replace');fatal={k:text.count(k)for k in ['HOST_BLOCK_FAULT','HOST_INDIRECT_UNMAPPED','T1935_FATAL']};roots=re.findall(r'T1948_IDENTITY[^\n]*',text)
 z=D/(n+'.log.gz')
 if not z.exists():
  with log.open('rb')as a,gzip.open(z,'wb')as b:
   for block in iter(lambda:a.read(1024*1024),b''):b.write(block)
 q[n]=dict(status=x['status'],ime=x['ime'],returncode=x['returncode'],seconds=x['seconds'],elf=x['command'][-1],log_sha256=sha(log),compressed_log=dict(path=str(z),sha256=sha(z)),fatal_markers=fatal,roots=roots[-4:]);envs.append(x['environment'])
dif={k:[envs[0].get(k),envs[1].get(k)]for k in envs[0].keys()|envs[1].keys()if envs[0].get(k)!=envs[1].get(k)};assert set(dif)<={'ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES'}
assert [r['run']for r in w]==list(range(len(w)));assert all(r['mode']==('on'if i%2 else 'off')for i,r in enumerate(w))
checks=[]
for i,r in enumerate(w):
 p=O/('pair-'+str(i)+'-'+r['mode']);result=json.loads((p/'result.json').read_text());assert result['failure']is None;by={a['label']:a for a in map(json.loads,(p/'snapshots.jsonl').read_text().splitlines())}
 for label in ['stabilization-start','stabilization-end','window-1-start','window-1-end']:
  x=by[label]['witness'];assert x['status']=='PASS_TYPED_RESTORATION'and x['logical_map']=='MapNOR01'and x['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000'
 if r['mode']=='on':assert r['variant']['native_enabled']==r['variant']['coop_wait_enabled']==1 and r['variant']['lift_coop_parks']==0
 checks.append(dict(run=i,mode=r['mode'],pid=result['pid'],remote=result['remote'],elf=result['binary'],result_sha256=sha(p/'result.json'),snapshots_sha256=sha(p/'snapshots.jsonl'),clocks_sha256=sha(p/'clocks.jsonl')))
def stats(v):
 m=st.median(v);return dict(mean=st.mean(v),median=m,sd=st.stdev(v),mad=st.median(abs(x-m)for x in v),minimum=min(v),maximum=max(v))
summary={}
if len(w)>=4:
 for name,fn in [('main_ms_frame',lambda r:r['cpu_ms_frame']['main']),('submitflip_s',lambda r:r['submitflip_s'])]:
  off=[fn(r)for r in w if r['mode']=='off'];on=[fn(r)for r in w if r['mode']=='on'];paired=[100*(b/a-1)for a,b in zip(off,on)];summary[name]=dict(off=stats(off),on=stats(on),paired=paired,paired_stats=stats(paired))
bank=None
if len(w)==16:
 adb='C:/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe';script='; '.join('if test -d /proc/'+c['pid']+'; then echo LIVE:'+c['pid']+'; else echo STOPPED:'+c['pid']+'; fi'for c in checks)
 p=subprocess.run([adb,'-s','ff1a3e43','shell',script],capture_output=True,text=True,timeout=60);assert p.returncode==0;assert 'LIVE:'not in p.stdout;bank=dict(owned_guest_processes_stopped=True,check=p.stdout,configuration_changes='None; clocks and thermal state only observed. Per-run save working copies retained; original saves read-only.',logs_preserved=True)
x=dict(task='T3385',status='COMPLETE_EIGHT_PAIRS_IME_UNPROVEN'if len(w)==16 else 'IN_PROGRESS',valid_pairs=len(w)//2,windows=len(w),qemu=q,environment_differences=dif,summary=summary,runs=checks,bank_restoration=bank,pending_E2=['IME not observed in either original/control QEMU route; no PASS_IME and no attribution to delta.','Final NRO/ISA/physical gates belong to E2; these Thor measurements are native-mode per-ID conditions only.'],limits=['Cooperative parks=0 in native Thor mode; no fiber-parking speedup claim.','Eight native-mode pairs do not close global-lock elimination hito 5.1.','Directed banks are not an IME gate.']);(D/'evaluation.json').write_text(json.dumps(x,indent=2));print(x['status'],json.dumps(summary),flush=True)
