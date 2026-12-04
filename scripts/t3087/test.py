"""python scripts/t3087/test.py <out/t3087/example>; retains reproducible fixtures."""
import copy
import json
import sys
from pathlib import Path
import analyze as m

out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
specs = {}
for label, cost in [('control', 10), ('f1', 8)]:
    run = out / label
    run.mkdir(exist_ok=True)
    lines = ['OVERLAY MARK tramo=1 ts=0']
    for seq in range(22):
        lines.append(f'build={label} run=bank tick={seq*5000} SAMPLER seq={seq} frames={seq*100} cpu_main_ms=1000 cpu_cp_ms=500 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200')
    (run/'t8-telemetry.log').write_text('\n'.join(lines)+'\n')
    records = [dict(schema=1, state='recording', capacity=40000)]
    for frame in range(1,2101):
        records.append(dict(frame=frame, present_ns=cost*1000000, ticket_wait_ns=3000000, wait_gpu_idle_ns=4000000, other_ns=(cost-7)*1000000, stage=3, result=0, ticket_overflow=0, tickets=[dict(ticket=frame, wait_ns=3000000)]))
    records.append(dict(state='closed',frames=2100,retained=2100,dropped=0, **{k:sum(r[k] for r in records[1:]) for k in m.KEYS[:3]}))
    trace = run/'present-waits.jsonl'
    def write(rs):
        trace.write_text(''.join(json.dumps(r)+'\n' for r in rs))
    write(records)
    align = dict(trace_sha256=m.digest(trace), telemetry_sha256=m.digest(run/'t8-telemetry.log'), evidence='SYNTHETIC BANK joint snapshots, not physical measurements', points=[dict(seq=s,present_frame=s*100) for s in range(22)])
    alignment = run/'alignment.json'
    alignment.write_text(json.dumps(align))
    spec = dict(run_dir=str(run), alignment=str(alignment))
    specs[label] = spec
    result = m.analyze(spec)
    assert result['eligible'], result
    assert all(w['frames']==400 and w['ms_frame']['present_ns']==cost for w in result['windows'])
    assert all(w['ms_frame']['other_ns']==cost-7 for w in result['windows'])
    if label != 'control':
        continue
    def rejected(rs, why):
        write(rs)
        # Rebind hash deliberately: test semantic validation, not just hash mismatch.
        a = dict(align, trace_sha256=m.digest(trace))
        alignment.write_text(json.dumps(a))
        r = m.analyze(spec)
        assert not r['eligible'], why
    rejected(records[:-1], 'truncated close')
    for field in ('dropped','retained','present_ns'):
        bad=copy.deepcopy(records);bad[-1][field]+=1;rejected(bad,field)
    for field in ('other_ns','ticket_overflow','ticket_wait_ns','result','stage'):
        bad=copy.deepcopy(records);bad[30][field]+=1;rejected(bad,field)
    bad=copy.deepcopy(records);bad[30]['frame']=29;rejected(bad,'duplicate')
    write(records)
    for mutation in ('duplicate','offset','missing','hash','evidence'):
        a=copy.deepcopy(align)
        if mutation=='duplicate':a['points'].append(a['points'][7])
        if mutation=='offset':a['points'][7]['present_frame']+=1
        if mutation=='missing':a['points'].pop(7)
        if mutation=='hash':a['trace_sha256']='bad'
        if mutation=='evidence':a['evidence']=''
        alignment.write_text(json.dumps(a));assert not m.analyze(spec)['eligible'],mutation
    alignment.write_text(json.dumps(align))
    log=run/'t8-telemetry.log';original=log.read_text()
    log.write_text(original.replace('seq=8 ', 'seq=10 '));assert not m.analyze(spec)['eligible']
    log.write_text(original)
sessions={k:m.analyze(v) for k,v in specs.items()}
comparison=m.compare(sessions)
assert comparison['eligible']
assert all(w['f1_minus_control_ms_frame']['present_ns']==-2 for w in comparison['windows'])
(out/'specs.json').write_text(json.dumps(specs,indent=2)+'\n')
(out/'expected.json').write_text(json.dumps(dict(sessions=sessions,comparison=comparison),indent=2)+'\n')
print('PASS: reconciled windows; incomplete close, losses, totals, gaps, ambiguous/missing alignment rejected; comparison -2 ms/frame')
