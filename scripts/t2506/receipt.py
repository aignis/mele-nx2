"""Summarize already collected crash evidence, without FTP or production writes."""
from pathlib import Path
import json,hashlib,shutil
root=Path('V:/masseffect/me1-sw2/out/t2506-runs')
m=json.loads((root/'manifest.sha256.json').read_text())
for f in m['files']:
 p=Path(f['local']);assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
build='c6fabc0b5784184492e4b07f51324d4f'
nro=Path('V:/masseffect/me1-sw2/out/t2495-compose22/switch/F4-22-ME1.nro')
with nro.open('rb') as f:f.seek(0x40);assert f.read(16).hex()==build
runs=[]
for p in sorted((root/build).iterdir()):
 texts={x.name:x.read_text(errors='replace') for x in p.glob('*.log')}
 begin=f'RUN_BEGIN build={build} run={p.name}'
 assert begin in (p/'session.partial').read_text()
 up=texts['t8-upstream.log'].splitlines();terminal=texts['terminal.log'].splitlines()
 assert '2026-12-03 13:2' in up[-2] # local console clock; upload completed 13:25:55
 runs.append(dict(run=p.name,local=str(p),run_begin=begin,last_upstream=up[-2:],last_terminal=terminal[-3:],last_emergency=texts['emergency.log'].splitlines()[-1],gpu_fatal=texts['t8-fatal.log'].splitlines()[:8],run_end=any('RUN_END' in t for t in texts.values()),remote_archived=False))
r=dict(task='T2506',status='COLLECTED_VERIFIED',build=build,candidate_sha256='7a1529cbb48c30c2fea246261535bc8381ebc709623e4dd157b4ee966d41ddc8',upload_end_utc='2026-12-03T12:25:55.955121+00:00',run_error_console_times=['2026-12-03 13:26:50.474','2026-12-03 13:27:13.013'],time_limit='Console timestamps interpreted as local Europe/Madrid; build identity and RUN_BEGIN match exact uploaded NRO header.',manifest=str(root/'manifest.sha256.json'),manifest_sha256=hashlib.sha256((root/'manifest.sha256.json').read_bytes()).hexdigest(),files=len(m['files']),bytes=sum(f['bytes'] for f in m['files']),runs=runs,remote_preserved=True,reason='No RUN_END; session.partial retained. No archive, config write, or NRO upload.',ftp_closed=True,missing_optional=['/atmosphere: 550 Directory unavailable','/switch/logs: 550 Directory unavailable','/switch/crash.log: 550 File unavailable','/me1/crash.log: 550 File unavailable'],discovery_receipts=['out/t2506-discovery-retry.json','out/t2506-initial/receipt.json'],disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ('C','V')})
Path('metadata/tasks/T2506/receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print('PASS',r['files'],r['bytes'],'runs',len(runs))
