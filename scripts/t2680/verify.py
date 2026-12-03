"""Validate one collected V1 protocol; no performance comparison."""
import hashlib,json,re,statistics,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2680';W=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def protocol(p):
    logs={f.name:f.read_text(errors='replace') for f in p.glob('*.log')};marks=set();enabled=[];disabled=[]
    for name,text in logs.items():
        marks.update((int(a),int(b)) for a,b in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',text))
        for n,line in enumerate(text.splitlines(),1):
            if 'GFX_DIAG enabled' in line:enabled.append(dict(file=name,line=n,text=line))
            if 'GFX_DIAG disabled' in line:disabled.append(dict(file=name,line=n,text=line))
    reasons=[]
    if not enabled:reasons.append('GFX_DIAG enabled absent')
    for name,text in logs.items():
        if 'GFX_DIAG disabled' in text and text.rfind('GFX_DIAG disabled')>text.rfind('GFX_DIAG enabled'):
            reasons.append(name+': final logged diagnostic state disabled')
        if 'OVERLAY MARK' in text and 'GFX_DIAG enabled' in text and text.find('GFX_DIAG enabled')>text.find('OVERLAY MARK'):
            reasons.append(name+': activation first evidenced after marker')
    if len(marks)!=1:reasons.append('Expected exactly one distinct OVERLAY MARK; found '+str(len(marks)))
    result=dict(mark_events=sorted(marks),gfx_enabled_evidence=enabled,gfx_disabled_evidence=disabled,windows=[],reasons=reasons,limits=['Logs cannot independently prove same save/view, no movement/pause or overlay closed before5s; operator protocol still applies.'])
    if len(marks)!=1:result['protocol_correct']=False;return result
    anchor=next(iter(marks))[1]//1000000;rows={};ids=set()
    for line in logs.get('t8-telemetry.log','').splitlines():
        if ' SAMPLER ' not in line:continue
        h,b=line.split(' SAMPLER ',1);fields=dict(re.findall(r'(\w+)=([^\s]+)',h+' '+b.split(' T63 ',1)[0]))
        row={k:int(fields[k]) for k in ['tick','seq','frames','clk_cpu_mhz','clk_gpu_mhz','clk_emc_mhz','errno','snapshot_busy','snapshot_error','final','valid'] if k in fields}
        ids.add((fields.get('build'),fields.get('run')))
        if row['seq'] in rows and rows[row['seq']]!=row:reasons.append('Conflicting SAMPLER sequence')
        rows[row['seq']]=row
    rows=sorted(rows.values(),key=lambda r:r['tick']);result['sampler_identities']=sorted(ids);result['anchor_tick_ms']=anchor
    result['coverage_after_mark_seconds']=(max((r['tick'] for r in rows),default=anchor)-anchor)/1000
    if result['coverage_after_mark_seconds']<95:reasons.append('SAMPLER coverage ends before mark+95s')
    for lo,hi in [(35,55),(55,75),(75,95)]:
        inside=[r for r in rows if anchor+lo*1000<=r['tick']<=anchor+hi*1000];intervals=[];invalid=[]
        for a,b in zip(inside,inside[1:]):
            dt=(b['tick']-a['tick'])/1000;frames=b['frames']-a['frames']
            ok=frames>0 and 0<dt<=7 and b['seq']==a['seq']+1
            ok=ok and all(r.get(k)==v for r in (a,b) for k,v in [('clk_cpu_mhz',998),('clk_gpu_mhz',1007),('clk_emc_mhz',3200),('errno',0),('snapshot_busy',0),('snapshot_error',0),('final',0),('valid',1)])
            if ok:intervals.append(dict(start_seq=a['seq'],end_seq=b['seq'],frames=frames,seconds=dt,clocks_mhz=[b['clk_cpu_mhz'],b['clk_gpu_mhz'],b['clk_emc_mhz']]))
            else:invalid.append(dict(start=a,end=b))
        rates=[i['frames']/i['seconds'] for i in intervals];cv=statistics.stdev(rates)/statistics.mean(rates) if len(rates)>1 else None;seconds=sum(i['seconds'] for i in intervals)
        good=not invalid and seconds>=13 and cv is not None and cv<=.10
        result['windows'].append(dict(seconds_after_mark=[lo,hi],covered_seconds=seconds,frames=sum(i['frames'] for i in intervals),cadence_cv=cv,intervals=intervals,invalid_intervals=invalid,eligible=good))
        if not good:reasons.append(str(lo)+'-'+str(hi)+'s fails coverage/sequence/clocks/flags/cadence criterion')
    result['protocol_correct']=not reasons;return result

def main():
    cpath=O/'collection/receipt.json';c=json.loads(cpath.read_text());assert c['complete'] and len(c['archives'])==1 and c['archives'][0]['complete']
    mpath=O/'collection/v1/manifest.sha256.json';m=json.loads(mpath.read_text());assert m['complete'];files=[]
    for f in m['files']:
        p=Path(f['local']);p=p if p.is_absolute() else R/p
        assert f['verified'] and f['complete'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256'];files.append(dict(f,local=str(p)))
    runs=c['selected_runs']['v1'];assert len(runs)==1
    batch=json.loads((O/'batch.json').read_text());b=batch['builds'][0];run=runs[0];p=O/'collection/v1'/b['build']/run
    assert {'build='+b['build'],'run='+run}<=set((p/'session.partial').read_text().split())
    verdict=protocol(p)
    if verdict.get('sampler_identities')!=[(b['build'],run)]:verdict['reasons'].append('SAMPLER identity missing/mismatch');verdict['protocol_correct']=False
    result=dict(task='T2680',transfer_verified=True,build=b['build'],run=run,nro_sha256=b['sha256'],run_dir=str(p),files=files,collection_receipt=str(cpath),collection_sha256=sha(cpath),protocol=verdict,commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip())
    (O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PROTOCOL',verdict['protocol_correct'],verdict['reasons'])
if __name__=='__main__':main()
