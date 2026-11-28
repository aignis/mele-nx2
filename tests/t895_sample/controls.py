#!/usr/bin/env python3
"""Explicit heavy operation: only run after T894 release. No wall fallback."""
from pathlib import Path
import argparse, fcntl, hashlib, json, os, statistics, struct, subprocess
p=argparse.ArgumentParser();p.add_argument('--release-t894',action='store_true',required=True)
p.add_argument('--resume',action='store_true')
p.add_argument('--iterations',type=int,default=4_000_000_000);p.add_argument('--pairs',type=int,default=7)
a=p.parse_args();assert a.pairs>=5 and a.iterations>0
root=Path(__file__).resolve().parents[2];out=root/'out/t895_controls';out.mkdir(parents=True,exist_ok=a.resume)
lock=open('/home/icasula/qemu-bank.lock','a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
cmd=['aarch64-linux-gnu-gcc','-O2','-g','-static','-pthread','-Wall','-Wextra',str(Path(__file__).with_name('control.c')),'-o',str(out/'control'),'-lrt']
if not a.resume:
 (out/'build-command.json').write_text(json.dumps(cmd));subprocess.run(cmd,check=True)
else:
 assert json.loads((out/'build-command.json').read_text())==cmd
 # Resume only outputs of the unchanged collector/control from the reviewed base.
 for name in ['collector.h','control.c']:
  original=subprocess.check_output(['git','-C',str(root),'show','38cbfc97:tests/t895_sample/'+name])
  assert original==Path(__file__).with_name(name).read_bytes(), 'Changed control: use a fresh output directory'

results=[]
def run(mode,on,index):
    case=out/f'{index}-{mode}-{int(on)}';case.mkdir(exist_ok=a.resume)
    cmd=['qemu-aarch64-static']
    if on:cmd+=['-E','ME1_SAMPLE_FILE='+str(case/'raw.bin'),'-E','ME1_SAMPLE_META='+str(case/'timer.jsonl')]
    cmd += [str(out/'control'),mode,str(a.iterations)]
    env={k:v for k,v in os.environ.items() if not k.startswith(('ME1_','T84_'))}
    if a.resume and (case/'stdout.log').exists():
        assert json.loads((case/'command.json').read_text())==cmd
        stdout=(case/'stdout.log').read_text()
    else:
        (case/'command.json').write_text(json.dumps(cmd))
        q=subprocess.run(cmd,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=1200)
        (case/'stdout.log').write_text(q.stdout);(case/'stderr.log').write_text(q.stderr)
        assert q.returncode==0,('unsupported timer / control failure',case,q.returncode)
        stdout=q.stdout
    result=json.loads(stdout.strip().splitlines()[-1]);result['case']=str(case)
    if on:
        meta=[json.loads(x) for x in (case/'timer.jsonl').read_text().splitlines()]
        assert [x['event'] for x in meta]==['created','armed','disarmed'],meta
        m=meta[-1];raw=(case/'raw.bin').read_bytes();assert len(raw)%64==0
        rows=list(struct.iter_unpack('<QQqQQQQQ',raw))
        assert not any(m[k] for k in ['write_errors','write_errno','foreign_signals','counter_overflow']),m
        assert len(rows)==m['delivered']
        assert all(x[0]==i+1 and x[1]==result['tid']==m['tid'] and x[2]==-1 and x[3]>0 and x[3]%4==0 for i,x in enumerate(rows))
        accounted=m['delivered']+m['overruns']+m['drained']+m['drained_overruns']
        if mode in ('sleep','worker'):
            assert m['cpu_delta_ns']<10_000_000 and accounted==0,(mode,m)
        else:
            assert m['cpu_delta_ns']>=10_000_000_000,('increase fixed iterations',m)
            expected=m['cpu_delta_ns']/m['period_ns'];error=abs(accounted-expected)/expected
            assert error<=.05,('count differs from thread CPU by >5%',m,error)
            # Lost expirations cannot support an unbiased PC profile.
            if mode=='blocked':
                assert m['overruns']+m['drained_overruns']>0,('si_overrun not preserved under QEMU',m)
            result['pc_samples_complete']=m['overruns']==m['drained_overruns']==0
            result['count_relative_error']=error
        result['timer']=m
    results.append(result);(out/'partial.json').write_text(json.dumps(results,indent=2));return result
try:
    run('sleep',True,'gate');run('worker',True,'gate');run('blocked',True,'gate')
    # Warm both paths, discard timings; same fixed iteration count.
    run('fixed',False,'warm');run('fixed',True,'warm')
    pairs=[]
    for i in range(a.pairs):
        order=[False,True] if i%2==0 else [True,False]
        rows={on:run('fixed',on,i) for on in order}
        off,on=rows[False],rows[True]
        assert off['iterations']==on['iterations'] and off['checksum']==on['checksum']
        pairs.append({k:on[k]/off[k]-1 for k in ['cpu_ns','wall_ns']})
    med={k:statistics.median(x[k] for x in pairs) for k in pairs[0]}
    synthetic_overhead_pass=med['cpu_ns']<=.02 and med['wall_ns']<=.02
    report=dict(collector_sha256=hashlib.sha256(Path(__file__).with_name('collector.h').read_bytes()).hexdigest(),control_sha256=hashlib.sha256(Path(__file__).with_name('control.c').read_bytes()).hexdigest(),status='PASS',synthetic_overhead_pass=synthetic_overhead_pass,metric='thread_cpu',period_ns=10_000_000,pairs=pairs,median_overhead=med,results=results)
except Exception as e:
    (out/'result.json').write_text(json.dumps(dict(status='FAIL',error=str(e),results=results),indent=2));raise
(out/'result.json').write_text(json.dumps(report,indent=2));print(json.dumps(dict(status='PASS',median_overhead=med)))
