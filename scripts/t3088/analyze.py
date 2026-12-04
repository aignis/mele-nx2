"""Per-invocation: analyze.py trace present-waits.jsonl output.json
Windows: analyze.py windows specs.json output.json (control/f1 run_dir only).
Window mode requires the recorded present_bridge fields, never inferred IDs.
"""
import sys, json, re, importlib.util
from pathlib import Path
p=Path(__file__).parents[1]/'t3087/analyze.py'
s=importlib.util.spec_from_file_location('present_analysis',p)
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def invocation(path):
    rows=m.trace(path,successful=False)
    return dict(eligible=True, scope='all retained invocations, including errors; no SAMPLER alignment or window claim', frames=len(rows), errors=sum(r['result']!=0 for r in rows.values()), totals_ns={k:sum(r[k] for r in rows.values()) for k in m.KEYS}, ms_invocation={k:sum(r[k] for r in rows.values())/len(rows)/1e6 for k in m.KEYS} if rows else {}, invocations=list(rows.values()))

def recorded(spec, output_dir, label):
    run=Path(spec['run_dir']);points=[]
    telemetry=m.windows834.analyze(dict(run_dir=str(run),diagnostic='off'))
    m.require(telemetry['eligible'], '; '.join(telemetry['reasons']))
    needed={s for w in telemetry['windows'] for i in w['intervals'] for s in (i['seq']-1,i['seq'])}
    for line in (run/'t8-telemetry.log').read_text().splitlines():
        if 'SAMPLER seq=' not in line:continue
        f=dict(re.findall(r'(\w+)=([^ ]+)',line))
        if int(f['seq']) not in needed:continue
        m.require(f.get('present_bridge_valid')=='1', 'missing/invalid recorded present bridge')
        m.require(f['present_before']==f['present_after'], 'present crossed snapshot')
        points.append(dict(seq=int(f['seq']),present_frame=int(f['present_before'])))
    path=output_dir/(label+'-alignment.json')
    path.write_text(json.dumps(dict(trace_sha256=m.digest(run/'present-waits.jsonl'),telemetry_sha256=m.digest(run/'t8-telemetry.log'),evidence='T3088 recorded boundary before/after profile_source; both idle, loss/error free, identical prefix',points=points),indent=2)+'\n')
    return m.analyze(dict(run_dir=str(run),alignment=str(path)))

if __name__=='__main__':
    mode,src,dst=sys.argv[1:];dst=Path(dst);dst.parent.mkdir(parents=True,exist_ok=True)
    try:
        if mode=='trace':result=invocation(Path(src))
        else:
            m.require(mode=='windows','mode must be trace/windows')
            sessions={k:recorded(v,dst.parent,k) for k,v in json.loads(Path(src).read_text()).items()}
            result=dict(sessions=sessions,comparison=m.compare(sessions));result['eligible']=result['comparison']['eligible']
    except (ValueError,AssertionError,KeyError,OSError,TypeError) as e:result=dict(eligible=False,reasons=[str(e)])
    dst.write_text(json.dumps(result,indent=2)+'\n')
    sys.exit(0 if result['eligible'] else 2)
