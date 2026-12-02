"""ABI2 offline reader. python scripts/t2235/analyze.py capture.json --out result.json
Input: status[11], records (eight-u64 lists or named dictionaries), cursor,
arm/stop witnesses, window {start_ns,end_ns,required_ns}, persistence_verified,
optional threads [{tid,generation,start_ns,end_ns,role}], objects likewise.
Binary adapter: --records-bin FILE (little-endian 8Q); JSON remains the evidence envelope.
"""
import argparse, collections, hashlib, json, struct
from pathlib import Path
FIELDS = 'serial ns tid kind batch frame object value'.split()
STATUS = 'version enabled record_bytes capacity attempts lost armed head tail inflight sealed'.split()
PAIRS = {1:2,5:6,7:8,10:11,12:13,14:15,16:17,18:19,20:21,23:24}
CONTRACT = 'metadata/t2230/contract.json'
SOURCE = '5d7eb406734ce0c3be6587ace25765d89eec5cd6'

def analyze(d, contract):
    errors=[]; gaps=[]
    def require(ok, reason):
        if not ok: errors.append(reason)
    raw=d.get('status',[])
    require(isinstance(raw,list) and len(raw)==11,'status must contain exactly 11 words; ABI1 rejected')
    if len(raw)!=11: return dict(status='INCOMPLETE',errors=errors)
    require(all(type(v)==int and 0<=v<2**64 for v in raw),'invalid status uint64')
    if errors:return dict(status='INCOMPLETE',errors=errors)
    s=dict(zip(STATUS,raw)); abi=contract['abi']
    require((s['version'],s['enabled'],s['record_bytes'],s['capacity'])==(2,1,64,abi['capacity']),'ABI/layout/enable mismatch')
    require(s['armed']==0 and d.get('arm') is True,'Arm witness missing or final gate still armed after Stop')
    require(d.get('stop') is True and s['sealed']==1 and s['inflight']==0,'Stop/seal not accredited')
    require(s['head']==s['tail']==d.get('cursor'),'final drain/cursor mismatch')
    require(s['attempts']==s['tail']+s['lost'],'attempt conservation failed')
    require(s['lost']==0,'lost events')
    require(d.get('persistence_verified') is True,'persistence not verified')
    w=d.get('window',{})
    require(all(type(w.get(k))==int for k in ('start_ns','end_ns','required_ns')) and w.get('required_ns',0)>0 and w.get('end_ns',0)-w.get('start_ns',0)>=w.get('required_ns',1),'duration not accredited')
    # Optional intermediate snapshots are checked in controller order, never sorted.
    phases={'initial':0,'armed':1,'stopped':2,'sealed':3}; previous=-1
    for snapshot in d.get('status_history',[]):
        phase=snapshot.get('phase'); words=snapshot.get('status',[])
        require(phase in phases and phases.get(phase,-1)>=previous,'invalid controller transition order')
        previous=phases.get(phase,-1)
        require(len(words)==11,'invalid transition status width')
        if len(words)==11:
            gate,flight,sealed=words[6],words[9],words[10]
            require(gate==(1 if phase=='armed' else 0),'incoherent transition gate')
            require(not sealed or (not gate and flight==0),'incoherent seal/inflight')
            if phase=='sealed':require(sealed==1,'seal witness missing')
            if phase=='armed':require(sealed==0,'armed and sealed')
    records=[]
    for i,r in enumerate(d.get('records',[])):
        if isinstance(r,list) and len(r)==8:r=dict(zip(FIELDS,r))
        if not isinstance(r,dict) or any(type(r.get(k))!=int or not 0<=r[k]<2**64 for k in FIELDS):
            errors.append('invalid record '+str(i));continue
        records.append(r)
    require(len(records)==s['head'],'persisted record count mismatch')
    require(all(r['serial']==i+1 for i,r in enumerate(records)),'serial holes/duplicates/order (cursor starts zero)')
    kinds={int(v):k for k,v in abi['kind_codes'].items()}
    runtime=json.loads((Path(__file__).resolve().parents[2]/'scripts/t2221/receipt.json').read_text())
    rt_kinds={int(v):k for k,v in runtime['kind_codes'].items()}
    lifecycle=json.loads((Path(__file__).resolve().parents[2]/'scripts/t2221/lifecycle-receipt.json').read_text())
    rt_kinds.update({int(v):k for k,v in lifecycle['new_kinds'].items()})
    kinds.update(rt_kinds)
    rt_rows=[]; rt_pending={}; rt_spans=[]; native_lifetimes={}
    stacks=collections.defaultdict(list); spans=[]; edges=[]; index=collections.defaultdict(list)
    def identity(r,field,table):
        matches=[x for x in d.get(table,[]) if x.get(field)==r[field] and x.get('start_ns',2**64)<=r['ns']<x.get('end_ns',2**64)]
        if len(matches)==1 and type(matches[0].get('generation'))==int:return matches[0]['generation']
        gaps.append(dict(serial=r['serial'],field=field,reason='no medido: lifecycle/generation missing or ambiguous'))
        return None
    for r in records:
        k=r['kind']; require(k in kinds,'unknown kind '+str(k))
        if k in rt_kinds:
            # Runtime id/generation occupy renderer batch/frame words: never frame hints.
            row=dict(serial=r['serial'],ns=r['ns'],emitter_tid=r['tid'],kind=rt_kinds[k],id=r['batch'],generation=r['frame'],object=r['object'],value=r['value'])
            if k in (129,138,141,144):row['signed_result']=r['value'] if r['value']<2**63 else r['value']-2**64
            if k==131:row['causal_wakeup']='no medido'
            if k in (136,137,138,143,144,145,146):row['sampled_tid']=r['batch']
            if k==134:row['sampled_tid']=r['value']
            if k==145:row.update(raw_final_cpu_ticks=r['value'],cpu_ns=None)
            if k==147:row['tick_frequency_hz']=r['value']
            if k in (136,137,138,143,144,145,146):
                nk=(r['batch'],r['frame'],r['object'])
                native=native_lifetimes.setdefault(nk,dict(sampled_tid=nk[0],generation=nk[1],handle=nk[2],events=[],retirement_observed=False,close_results=[],final_ticks=[],entry=None))
                native['events'].append(r['serial'])
                if k==143:native['retirement_observed']=True
                if k==144:native['close_results'].append(dict(serial=r['serial'],result=row['signed_result']))
                if k==145:native['final_ticks'].append(dict(serial=r['serial'],ticks=r['value']))
                if k==146:native['entry']=r['value']
                # NATIVE snapshots also include retired entries: they never resurrect a lifetime.
            rt_rows.append(row)
            key=(r['tid'],r['batch'],r['frame'],r['object'])
            if k==128:
                if key in rt_pending:gaps.append(dict(serial=r['serial'],reason='duplicate runtime wait begin'))
                rt_pending[key]=r
            elif k==129:
                a=rt_pending.pop(key,None)
                if a is None:gaps.append(dict(serial=r['serial'],reason='unpaired runtime wait end'))
                elif r['ns']<a['ns']:errors.append('negative runtime span')
                else:rt_spans.append(dict(begin=a['serial'],end=r['serial'],elapsed_ns=r['ns']-a['ns'],result=row['signed_result'],blocked_ns=None,cpu_ns=None))
            continue
        tg=identity(r,'tid','threads'); og=identity(r,'object','objects') if r['object'] else None
        r=dict(r,kind_name=kinds.get(k,'unknown'),thread_generation=tg,object_generation=og)
        index[(r['tid'],tg,r['object'],og,r['batch'],r['frame'])].append(r['serial'])
        # Never pair an address or TID across an unaccredited lifecycle.
        key=(r['tid'],tg,r['object'],og,r['batch'],r['frame'],r['value'])
        safe=tg is not None and (r['object']==0 or og is not None)
        if k in PAIRS and safe:stacks[(key,k)].append(r)
        elif k in PAIRS.values() and safe:
            begin=next(b for b,e in PAIRS.items() if e==k); st=stacks[(key,begin)]
            if st:
                a=st.pop(); elapsed=r['ns']-a['ns']
                if elapsed<0:errors.append('negative paired timestamp span');continue
                spans.append(dict(begin=a['serial'],end=r['serial'],kind=kinds[k],elapsed_ns=elapsed,cpu_ns=None,blocked_ns=None,status='elapsed wrapper only; CPU/blocked no medido'))
            else:gaps.append(dict(serial=r['serial'],reason='unpaired end'))
        elif k in PAIRS or k in PAIRS.values():gaps.append(dict(serial=r['serial'],reason='unpaired: lifecycle no medido'))
        if k==4:edges.append(dict(serial=r['serial'],type='observed notification',tid=r['tid'],object=r['object'],batch=r['batch'],frame=r['frame'],causal_wakeup='no medido'))
    for st in stacks.values():
        for r in st:gaps.append(dict(serial=r['serial'],reason='unpaired begin'))
    for r in rt_pending.values():gaps.append(dict(serial=r['serial'],reason='unpaired runtime wait begin'))
    groups=[dict(tid=k[0],thread_generation=k[1],object=k[2],object_generation=k[3],batch=k[4],frame_hint=k[5],serials=v) for k,v in index.items()]
    return dict(status='INCOMPLETE' if errors else 'COMPLETE',errors=errors,final_status=s,runtime_event_contract=runtime['event_mapping'],native_lifetimes=list(native_lifetimes.values()),lifecycle_kind_codes=lifecycle['new_kinds'],runtime_kind_codes=runtime['kind_codes'],runtime_events=rt_rows,runtime_wait_spans=rt_spans,groups=groups,spans=spans,observed_edges=edges,gaps=gaps,
        limits=['Frame is epoch hint, not displayed-frame membership','Serial is reservation order, not scheduling/time order','Groups are observed shared identifiers, not proven critical path','Missing lifecycle and unpaired spans remain no medido','No waits inferred by subtraction; no GPU duration inferred from submit'],contract_source=SOURCE)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('--out',required=True,type=Path);p.add_argument('--contract',type=Path,default=Path(__file__).resolve().parents[2]/CONTRACT);p.add_argument('--records-bin',type=Path);a=p.parse_args()
    d=json.loads(a.capture.read_text()); hashes={str(a.capture):hashlib.sha256(a.capture.read_bytes()).hexdigest()}
    if a.records_bin:
        b=a.records_bin.read_bytes()
        if len(b)%64:raise SystemExit('INCOMPLETE: truncated 64-byte record')
        d['records']=[list(r) for r in struct.iter_unpack('<8Q',b)];hashes[str(a.records_bin)]=hashlib.sha256(b).hexdigest()
    result=analyze(d,json.loads(a.contract.read_text()));result['input_sha256']=hashes;result['contract_sha256']=hashlib.sha256(a.contract.read_bytes()).hexdigest()
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2)+'\n');print(result['status']);return 2 if result['status']=='INCOMPLETE' else 0
if __name__=='__main__':raise SystemExit(main())
