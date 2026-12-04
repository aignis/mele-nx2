"""Proposed producer identity adapter; rejects legacy traces without identity.
python scripts/t3168/read.py SPEC.json RESULT.json
SPEC binds nro/nro_sha256, run, marker {tramo,timestamp_ns}, capture,
generation, session_log, overlay_log and joint_trace. Producer identity row
must persist build/run/marker/capture/generation. Final hook output pending.
"""
import hashlib,importlib.util,json,re,sys
from pathlib import Path
p=Path(__file__).parents[1]/'t3164/read.py';s=importlib.util.spec_from_file_location('wire',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(spec):
    nro=Path(spec['nro']);m.m.require(sha(nro)==spec['nro_sha256'],'NRO SHA mismatch')
    with nro.open('rb') as f:header=f.read(0x60)
    m.m.require(header[0x10:0x14]==b'NRO0','invalid NRO header')
    build=header[0x40:0x50].hex();m.m.require(int(build,16)>0,'missing NRO build ID')
    run=spec['run'];m.m.require(re.fullmatch('[0-9a-f]{32}',run) is not None,'invalid run ID')
    session=Path(spec['session_log']).read_text()
    ids=set(re.findall(r'build=([0-9a-f]{32}) run=([0-9a-f]{32})',session))
    m.m.require(ids=={(build,run)},'session NRO/run identity mismatch')
    m.m.require('RUN_BEGIN build='+build+' run='+run in session,'missing RUN_BEGIN')
    overlay=Path(spec['overlay_log']).read_text()
    markers=set((int(a),int(b)) for a,b in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',overlay))
    mark=spec['marker'];m.m.require(markers=={(mark['tramo'],mark['timestamp_ns'])},'missing/mixed marker')
    trace=Path(spec['joint_trace']);rows=[json.loads(l) for l in trace.read_text().splitlines()]
    identity=[r for r in rows if r.get('kind')=='identity']
    m.m.require(len(identity)==1 and rows[0].get('kind')=='identity','missing/duplicate producer identity record')
    expected=dict(kind='identity',schema=1,build=build,run=run,marker=mark,capture=spec['capture'],generation=spec['generation'])
    m.m.require(identity[0]==expected,'producer identity does not match NRO/run/mark/capture/generation')
    m.m.require(spec['capture']>0 and spec['generation']>0,'invalid capture/generation')
    for r in rows[1:]:
        if 'capture' in r:m.m.require(r['capture']==spec['capture'],'foreign capture in trace')
        if 'generation' in r:m.m.require(r['generation']==spec['generation'],'foreign generation in trace')
        if r.get('pending'):m.m.require(r['pending_generation']==spec['generation'],'foreign pending generation')
    # T3164 expects original cut/present/closed rows. Adapt in memory via a helper.
    clock_rows=[r for r in rows[1:]if r.get('kind')=='common_endpoint']
    if clock_rows:
        m.m.require([r['cut']for r in clock_rows]==[r['cut']for r in rows[1:]if r['kind']=='cut'],'common endpoint/cut mismatch')
        m.m.require(all(all(r['endpoint']['identity'][k]==expected[k]for k in ('build','run','marker','generation'))for r in clock_rows),'common endpoint root mismatch')
    if any(r.get('kind')in ('capture_event','event_close')for r in rows):
        s=importlib.util.spec_from_file_location('original_events',Path(__file__).parents[1]/'t3334/read.py');events=importlib.util.module_from_spec(s);s.loader.exec_module(events);events.read_events(rows)
    result=m.read_rows([r for r in rows[1:]if r.get('kind')not in ('common_endpoint','capture_event','event_close')],sha(trace))
    result.update(identity_verified=True,identity=expected,nro_sha256=spec['nro_sha256'],sources={k:dict(path=spec[k],sha256=sha(spec[k])) for k in ('session_log','overlay_log','joint_trace')},joint_session_eligible=False)
    return result
if __name__=='__main__':
    try:r=read(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
    except (ValueError,KeyError,TypeError,OSError) as e:r=dict(identity_verified=False,reasons=[str(e)])
    Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('identity_verified',r['identity_verified']);sys.exit(0 if r['identity_verified'] else 2)
