"""Verify preserved F1 files and separate sticky writer error from incomplete interval."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3583';O.mkdir(exist_ok=True);run='d5cfa0ce286c5c9638a607d098b29d6a';P=R/'out/t3581/collection/trees/3'/run
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
identity=next(x for x in json.loads((R/'out/t3581/runs.json').read_text()) if x['variant']=='F1');assert identity['run']==run and identity['nro_sha256'].startswith('1eae7d72')
verified=[]
for x in json.loads((R/'out/t3581/manifest.sha256.json').read_text())['files']:
 p=R/x['local'].replace('\\','/')
 if p.parent!=P:continue
 assert p.stat().st_size==x['bytes'] and sha(p)==x['sha256'];verified.append(dict(name=p.name,bytes=x['bytes'],sha256=x['sha256']))
assert len(verified)==21
terminal=(P/'terminal.log').read_text().splitlines();telemetry=(P/'t8-telemetry.log').read_text().splitlines();session=(P/'session.partial').read_text();bench=[json.loads(l) for l in (P/'off-autobench.jsonl').read_text().splitlines()];mark=bench[0]['mark_ms'];assert len(bench)==1
rows=[]
for l in telemetry:
 if 'SAMPLER' not in l:continue
 def val(k):return int(re.search(r'\b'+k+r'=(\d+)',l)[1])
 rows.append(dict(tick=val('tick'),seq=val('seq'),errno=val('errno'),final=val('final')))
err=next((dict(line=i,ns=int(re.search(r' ns=(\d+)',l)[1]),text=l.split(' payload=')[-1]) for i,l in enumerate(terminal,1) if 'TELEMETRY_ERROR' in l),None);assert err
last_ns=int(re.search(r' ns=(\d+)',terminal[-1])[1]);assert not any(x['final'] for x in rows)
presents=[json.loads(l) for l in (P/'present-waits.jsonl').read_text().splitlines()];closing=presents[-1];assert closing['state']=='closed' and closing['frames']==411 and closing['dropped']==0
first_nonzero=next(x for x in rows if x['errno']);assert first_nonzero['errno']==16
# Selected source, not current integration; retain stage attribution limit.
src=subprocess.check_output(['git','-C',str(R),'show','3e1a735c:runtime/switch/source/lift_session.c']).decode('utf-8-sig');assert 'telemetry_error("writer_busy", EBUSY)' in src and '__atomic_store_n(&telemetry_errno, EBUSY' in src
j=dict(task='T3583',identity=identity,verified_files=verified,mark_ms=mark,first_recorded_error=err,first_error_relative_mark_ms=err['ns']/1e6-mark,first_sampler_errno16=first_nonzero,samplers=rows,last_terminal_relative_mark_ms=last_ns/1e6-mark,done=False,final_sampler=False,run_end='RUN_END' in session or any('RUN_END' in l for l in telemetry),terminal_exit=any(re.search(r'event=(?:_exit|exit|svcBreak|main_return)\b',l) for l in terminal),presents=closing,
 findings=['16 is observed sampler errno, not evidence for CP summary code 16. Error predates MARK by ~81.710s; run is already contaminated at marking.','First recorded TELEMETRY_ERROR payload ends at build=: stage/errno suffix was lost in fragmented stderr sink. First sampler nonzero errno is 16. Exact first writer stage not physically recorded.','Selected source has explicit EBUSY contention path: lift_session_append_profile try-lock fails, sets writer_busy/errno/profile_io_error; next telemetry_write reports writer_busy. This is a plausible path, not proven against failed write/fsync errno without stage.','At mark, lift_off_bench_mark reports off_prior_sampler_error from sticky telemetry errno; capture_begin reset does not clear telemetry_errno. Thus HUD failure can be inherited, not a new OFF write failure.','Off MARK persisted. No DONE, final SAMPLER, RUN_END or terminal exit; cache Close log and present-waits closed show some shutdown. Last retained native terminal event is +70.056s, before 100s expiry.','No evidence proves DONE write failure: no attempted-DONE/close record; observed acquisition ends before deadline. Cannot distinguish external interruption, normal shutdown trigger, late blocked polling or unlogged tail I/O.','411 present records retained with closed accounting/no drops; 34 sampler rows and boot/scene/shader logs recoverable for diagnosis. Not a complete 100s performance pair; scene_ready remains unknown.'],
 proposed_minimal_change=['First make telemetry_report emit one bounded terminal record containing stage, captured errno and tick; preserve first-stage/first-errno independently of later reports. Current split stderr loses the decisive fields.','Do not clear EBUSY or accept invalid intervals. If writer_busy is confirmed, route competing profile append through existing bounded FIFO with original loss/error accounting, then test contention and exhaustion; no timing fix claimed now.','Do not modify OFF timer to manufacture DONE: original deadline had not been reached in retained evidence.'],limits=['No candidate modified or rebuilt; no physical root-cause attribution from errno alone.','Prior boot dir.fsync errno=2 marker is distinct from later telemetry errno16.'])
(O/'diagnosis.json').write_text(json.dumps(j,indent=2));print(json.dumps({k:v for k,v in j.items() if k not in ['verified_files','samplers','identity']},indent=2))
