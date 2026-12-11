"""python scripts/t3152/analyze.py RUN_DIRECTORY OUTPUT.json
T3150 coherent published endpoints; #834 OFF windows and exact frame deltas.
"""
import importlib.util,json,re,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3087/analyze.py';s=importlib.util.spec_from_file_location('legacy',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
from prefix import interval
PRODUCER='dfb82b55e98c57d4cc7b6efd2a31c4a2465550e9'

def endpoint(f):
    m.require(int(f['present_snapshot_state'])==1,'invalid coherent snapshot state')
    return dict(generation=int(f['present_generation']),present=int(f['present_id']),loss=0,valid=True,frames=int(f['frames']))

def recorded(run,out):
    run=Path(run);out=Path(out);out.parent.mkdir(parents=True,exist_ok=True)
    t=m.windows834.analyze(dict(run_dir=str(run),diagnostic='off'))
    m.require(t['eligible'],'; '.join(t['reasons']))
    rows=m.trace(run/'present-waits.jsonl');needed={s for w in t['windows'] for i in w['intervals'] for s in (i['seq']-1,i['seq'])};points={}
    for line in (run/'t8-telemetry.log').read_text().splitlines():
        if 'SAMPLER seq=' not in line:continue
        f=dict(re.findall(r'(\w+)=([^ ]+)',line));seq=int(f['seq'])
        if seq not in needed:continue
        ep=endpoint(f)
        m.require(seq not in points or points[seq]==ep,'conflicting published endpoint')
        points[seq]=ep
    m.require(needed==set(points),'missing coherent boundary')
    gens={p['generation'] for p in points.values()};m.require(len(gens)==1,'mixed published generations')
    gen=next(iter(gens));retained={(gen,i) for i in rows}
    for w in t['windows']:
        for i in w['intervals']:
            a,b=(points[k] for k in (i['seq']-1,i['seq']))
            m.require(b['frames']-a['frames']==i['frames'],'coherent/SAMPLER frame mismatch')
            interval(a,b,i['frames'],retained)
    alignment=out.with_suffix('.alignment.json')
    alignment.write_text(json.dumps(dict(trace_sha256=m.digest(run/'present-waits.jsonl'),telemetry_sha256=t['sha256'],evidence='T3150 single ReadPresent snapshot: state=1, same generation, delta-ID=delta-frames; recorded fields only',points=[dict(seq=s,present_frame=p['present']) for s,p in sorted(points.items())]),indent=2)+'\n')
    r=m.analyze(dict(run_dir=str(run),alignment=str(alignment)))
    r.update(producer_contract=PRODUCER,present_generation=gen,limits='OFF #834 complete intervals. Trace schema1 has no generation field: generation is evidenced by coherent SAMPLER endpoints, not independently by trace. No cross-stream CP/main mapping inferred.')
    return r

if __name__=='__main__':
    try:r=recorded(sys.argv[1],sys.argv[2])
    except (ValueError,AssertionError,KeyError,OSError,TypeError) as e:r=dict(eligible=False,reasons=[str(e)])
    Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('eligible',r['eligible']);sys.exit(0 if r['eligible'] else 2)
