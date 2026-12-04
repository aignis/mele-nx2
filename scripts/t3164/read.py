"""Read T3161 original joint-main.jsonl with the T3163 local delta validator.
python scripts/t3164/read.py TRACE.jsonl OUTPUT.json
"""
import importlib.util,json,hashlib,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3163/read.py';s=importlib.util.spec_from_file_location('cuts',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def read(path):
    rows=[json.loads(l) for l in Path(path).read_text().splitlines()]
    return read_rows(rows,hashlib.sha256(Path(path).read_bytes()).hexdigest())

def read_rows(rows,trace_sha256):
    m.require(all(r['kind'] in ('cut','present','closed') for r in rows),'unknown row kind')
    cuts=[r for r in rows if r['kind']=='cut'];ps=[r for r in rows if r['kind']=='present'];closed=[r for r in rows if r['kind']=='closed']
    m.require(len(closed)==1 and rows[-1]['kind']=='closed','missing/duplicate close')
    footer=closed[0];m.require(all(footer[k]==0 for k in ('loss','pending','unassigned_admissions','unassigned_overflow')),'loss/open/unassigned tail')
    m.require(len(cuts)>=2,'missing cuts')
    m.require(all(c['capture']==footer['capture'] for c in cuts) and footer['capture']>0,'mixed capture IDs')
    m.require(len({c['cut'] for c in cuts})==len(cuts),'duplicate cuts')
    presentations={}
    for r in ps:
        key=(r['generation'],r['present_id']);m.require(key not in presentations,'duplicate presentation')
        m.require(r['state']==1 and r['generation']>0 and r['present_id']>0,'invalid present identity/state')
        m.require(r['admitted_overflow']==r['waited_overflow']==0,'ticket list overflow')
        for k in ('admitted','waited'):
            m.require(all(m.integer(t,1) for t in r[k]) and len(set(r[k]))==len(r[k]),'unknown/duplicate tickets')
        presentations[key]=r
    complete=[];ambiguous=[]
    for a,b in zip(cuts,cuts[1:]):
        m.require(b['cut']==a['cut']+1,'cut gap')
        nc=[dict(id=str(c['cut']),generation=c['generation'],valid=c['state']==1,main_rc=c['rc'],handle=c['handle'],frequency_hz=c['frequency'],wall_ns=c['wall_ns'],main_ticks=c['ticks'],rv_frame=c['cut']) for c in (a,b)]
        # Validate raw delta even if the presentation association cannot be made.
        dummy=dict(generation=a['generation'],present_id=max(1,a['present_id']),start_cut=nc[0]['id'],end_cut=nc[1]['id'],admitted_tickets=[],waited_tickets=[],admitted_overflow=0,waited_overflow=0,association_complete=True)
        normalized=dict(schema='T3160-normalized-v1',loss=False,identity=dict(build=None,run=None,mark_ns=None,generation=a['generation']),cuts=nc,presentations=[dummy])
        raw=m.analyze(normalized,require_session_identity=False)['presentations'][0]
        reasons=[]
        if a['pending']!=1 or b['pending']!=1:reasons.append('open_present_edge')
        if a['pending_generation']!=a['generation'] or b['pending_generation']!=b['generation']:reasons.append('pending_generation_mismatch')
        if a['pending_id']!=a['present_id']+1 or b['pending_id']!=b['present_id']+1:reasons.append('ambiguous_publication_relation')
        if b['present_id']!=a['pending_id']:reasons.append('interval_does_not_close_start_pending_present')
        key=(a['pending_generation'],a['pending_id'])
        if key not in presentations:reasons.append('missing_pending_present')
        if reasons:
            ambiguous.append(dict(begin_cut=a['cut'],end_cut=b['cut'],raw_main_cpu_ticks=raw['main_cpu_ticks'],raw_main_cpu_ns=raw['main_cpu_ns'],raw_wall_ns=raw['wall_ns'],reasons=reasons));continue
        pr=presentations[key]
        normalized['presentations']=[dict(dummy,present_id=pr['present_id'],admitted_tickets=pr['admitted'],waited_tickets=pr['waited'])]
        complete.extend(m.analyze(normalized,require_session_identity=False)['presentations'])
    used={(p['generation'],p['present_id']) for p in complete}
    return dict(status='LOCAL_DELTAS_WITH_OPEN_EDGES' if ambiguous else 'LOCAL_DELTAS_VALID',trace_sha256=trace_sha256,capture=footer['capture'],session_identity_complete=False,intervals=complete,ambiguous_edges=ambiguous,unmapped_presentations=[p for k,p in presentations.items() if k not in used],joint_session_eligible=False,limits=['Original trace lacks build/run/mark timestamp; no session identity invented.','Only recorded pending/publication relations join consecutive RV_FRAME cuts.','Admitted and waited tickets remain distinct; CPU stays once per interval, never per ticket.','Not whole-session or physical performance evidence.'])
if __name__=='__main__':
    r=read(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print(r['status'],len(r['intervals']),'attributed deltas')

