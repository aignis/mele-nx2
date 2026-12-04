"""Reproduce db8e7046 producer failures; no extractor or production-source edits."""
from pathlib import Path
import subprocess as s,tarfile,io,json,hashlib,re,sys,time
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3254';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3254');B.mkdir(parents=True,exist_ok=True)
commit='db8e7046bf8e7958acd2f90ae532f7238aaae64f'
a=s.check_output(['git','--git-dir='+str(R/'.git'),'archive',commit,'runtime/switch/source','runtime/switch/profiler']);tarfile.open(fileobj=io.BytesIO(a)).extractall(B,filter='data');src=B/'runtime/switch/source'
proposal='--proposal' in sys.argv
if proposal:
 s.run(['patch','-p1','-i',str(W/'scripts/t3254/proposal.patch')],cwd=B,check=True,capture_output=True);O=O/'proposal';O.mkdir(exist_ok=True)
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g','-pthread','-ffunction-sections','-fdata-sections','-I'+str(src),'-I'+str(B/'runtime/switch/profiler'),str(W/'scripts/t3254/fixture.c'),'-Wl,--gc-sections','-o',str(B/'bank')];p=s.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
results=[]
for mode in ['lock','write','callback']:
 d=O/mode/str(time.time_ns());d.mkdir(parents=True,exist_ok=False);p=s.run(['qemu-aarch64-static',str(B/'bank'),mode],cwd=d,capture_output=True,text=True);(d/'stdout').write_text(p.stdout);(d/'stderr').write_text(p.stderr);assert p.returncode==0,p.stderr
 text=(d/'telemetry.log').read_text();rows=[dict(re.findall(r'(\w+)=([^ ]+)',l))for l in text.splitlines()if 'SAMPLER' in l];seq=[int(r['seq'])for r in rows];assert seq==([1,3,4]if mode!='callback' else [1,2,3,4]);assert all(r['errno']=='16' for r in rows[-2:])if mode!='callback' else all(r['errno']=='0'for r in rows)
 assert ('stage=writer_busy' in p.stderr)==(mode=='lock');assert ('stage=write errno=16' in p.stderr)==(mode=='write');assert sum(r['snapshot_error']=='1'for r in rows)==(mode=='callback')
 if proposal:
  last=rows[-1];assert [int(last[k]) for k in ['producer_lock_busy','producer_write_failures','producer_callback_failures']]==[int(mode=='lock'),int(mode=='write'),int(mode=='callback')]
 results.append(dict(mode=mode,run=str(d),rows=rows,stderr=p.stderr,state=p.stdout))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
run=next((R/'out/t3247/collection').glob('*/*/t8-telemetry.log')).parent
originals=[]
for name in ['t8-telemetry.log','terminal.log','emergency.log']:
 p=run/name;t=p.read_text(errors='replace');sam=[l for l in t.splitlines()if 'SAMPLER' in l];originals.append(dict(path=str(p),sha256=sha(p),sampler=len(sam),errno16=sum('errno=16 'in l for l in sam),snapshot_error1=sum('snapshot_error=1 'in l for l in sam),stages=[l for l in t.splitlines()if 'TELEMETRY_ERROR' in l]))
report=dict(task='T3254',producer_commit=commit,source_sha256=sha(src/'lift_session.c'),fixture_sha256=sha(W/'scripts/t3254/fixture.c'),command=cmd,execution='QEMU AArch64 Linux runtime bank (pf_switch_stop stubbed), real pthread contention, injected write EBUSY and callback -1',results=results,originals=originals,conclusion='Lock and write failures both lose seq=2 and leave sticky errno=16/write_failed=1. Recovery row itself is successful but formatted before writer_busy is drained. stderr stage distinguishes lock(writer_busy) vs write only if preserved. Callback failure persists a row with snapshot_error=1; later samples recover errno=0.',proposal='scripts/t3254/proposal.patch: process-lifetime cumulative atomic cause counters on every subsequent SAMPLER row, backward compatible extra fields; counts survive session restart and distinguish routes by deltas. Lock counter includes audio/profile contenders; write counter covers telemetry write errors. Existing errno and extractor unchanged. No retrospective inference from errno alone.',proposal_applied=proposal)
(O/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(results=[dict(mode=r['mode'],state=r['state'])for r in results],originals=originals),indent=2))

