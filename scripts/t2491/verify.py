"""Verify already downloaded F4 session and emit a compact handoff; no FTP."""
from pathlib import Path
import hashlib,json,re,zipfile,datetime
OUT=Path('V:/masseffect/me1-sw2/out/t2491')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
m_path=OUT/'collection/manifest.sha256.json'
m=json.loads(m_path.read_text())
assert m['complete'] and len(m['files'])==16
for f in m['files']:
 p=Path(f['local']);assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and sha(p)==f['sha256']
run=Path(m['files'][0]['local']).parent
build=run.parent.name;session=run.name
nro=Path('V:/masseffect/me1-sw2/out/t2438-f4-switch/F4-ME1.nro')
with nro.open('rb') as f:f.seek(0x40);header_build=f.read(16).hex()
assert header_build==build
expected=f'RUN_BEGIN build={build} run={session}'
assert (run/'session.partial').read_text().splitlines()[0]==expected
texts={p.name:p.read_text(errors='replace').splitlines() for p in run.iterdir() if p.is_file() and p.suffix in ('.log','.partial')}
def matches(name,pattern):return [dict(line=i+1,text=s) for i,s in enumerate(texts[name]) if re.search(pattern,s)]
up=texts['t8-upstream.log'];times=[re.search(r'^\[([^]]+)\]',s).group(1) for s in up if re.search(r'^\[([^]]+)\]',s)]
tel=texts['t8-telemetry.log'];samples=matches('t8-telemetry.log',r' SAMPLER ')
end=[dict(file=n,line=i+1,text=s) for n,lines in texts.items() for i,s in enumerate(lines) if s.startswith('RUN_END')]
archive=OUT/'session-evidence.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for f in m['files']:z.write(f['local'],str(Path(f['local']).relative_to(OUT/'collection')))
 z.write(m_path,'manifest.sha256.json')
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
r=dict(task='T2491',status='COLLECTED_VERIFIED_END_NOT_ESTABLISHED',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 build=build,run=session,remote='/me1/runs/'+build+'/'+session,local=str(run),
 manifest=str(m_path),manifest_sha256=sha(m_path),file_count=len(m['files']),bytes=m['total_bytes'],verification='16/16 local sizes and SHA256 rechecked against FTP collection manifest; remote LIST sizes verified by tools/sw2_ftp get',
 nro_build_id_source='First 16 bytes at NRO offset 0x40, lift_nro_io.c:39-52; RUN_BEGIN exact match. Only one session listed for exact F4 build.',nro_sha256=sha(nro),
 upload_receipt='metadata/tasks/T2471/ftp.json',upload_end_utc='2026-12-03T11:34:29.964774+00:00',
 upstream_first_local=times[0],upstream_last_local=times[-1],upstream_elapsed_seconds=(datetime.datetime.fromisoformat(times[-1])-datetime.datetime.fromisoformat(times[0])).total_seconds(),
 chronology_limit='Upstream local console wall timestamps start 12:37:03 after 12:35 upload window; no photo frame/time association. Persisted interval is not proof of reported ten-minute duration.',
 config=matches('emergency.log',r'OVERLAY CONFIG|LIFT_PERF CLOCK')[:8]+matches('candidate1354-va.log',r'phase=cfg_frozen|phase=OFF_UNACCREDITED'),
 renderarea=matches('t8-telemetry.log',r'T633 sample=0')[:1],sampler_count=len(samples),last_sampler=samples[-1],
 exit_evidence=dict(run_end=end,upstream_tail=up[-1],terminal_tail=texts['terminal.log'][-1],limit='Cache dumped is recorded, but RUN_END and a final sampler are absent. User test completion does not explicitly establish process termination; do not infer clean exit.'),
 archive=dict(remote_performed=False,reason='No RUN_END/final sampler or explicit process-stopped confirmation. Preserve pending run; archive only after termination is established.',local_zip=str(archive),sha256=sha(archive)),
 investigator_inputs=['t8-telemetry.log: 49 SAMPLER records including cp/game/gpu timing and synchronization counters','t8-upstream.log: renderer chronology/shader/pipeline messages','terminal.log: thread lifecycle/heartbeats; not all entries indicate terminal failure','t8-buffer.log: buffer upload/invalidation diagnostics','overlay.log and emergency.log: configuration/clock evidence'],
 limitations=['No new physical test','No renderer changes','No new FTP client','Blackbox binary/status and candidate115-final.log are empty; preserved as downloaded','No GPU OOM/DeviceLost attribution from file names or last log entry'])
for p in [OUT/'receipt.json',Path('metadata/tasks/T2491/receipt.json')]:p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
print(json.dumps(dict(status=r['status'],files=r['file_count'],bytes=r['bytes'],samplers=len(samples),start=times[0],end=times[-1],run_end=len(end))))
