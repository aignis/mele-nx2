"""Verify collected coherent crash and compare recorded symptoms with T2506."""
from pathlib import Path
import hashlib,json,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2518-runs';m=json.loads((O/'manifest.sha256.json').read_text())
for f in m['files']:
 p=Path(f['local']);assert f['complete'] and f['verified'] and p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
build='c808ffa9a9abf9ea61aed2d623793194';run='afa649f9bfb7f1bee9844ad7e3811cda';D=O/build/run
with (R/'out/t2513-coherent22/switch/F4-22-coherent-ME1.nro').open('rb') as f:f.seek(0x40);assert f.read(16).hex()==build
s=(D/'session.partial').read_text();assert f'RUN_BEGIN build={build} run={run}' in s
terminal=(D/'terminal.log').read_text().splitlines();emergency=(D/'emergency.log').read_text().splitlines();up=(D/'t8-upstream.log').read_text().splitlines();fatal=(D/'t8-fatal.log').read_text().splitlines();assert any('event=_exit' in l for l in terminal)
a=json.loads((R/'out/t2518-archive.json').read_text());assert a['archived']
old=json.loads(Path('metadata/tasks/T2506/receipt.json').read_text());assert all(x['last_upstream'][-1]==up[-1] for x in old['runs'])
r=dict(task='T2518',status='COLLECTED_VERIFIED_ARCHIVED',build=build,run=run,local=str(D),manifest=str(O/'manifest.sha256.json'),manifest_sha256=hashlib.sha256((O/'manifest.sha256.json').read_bytes()).hexdigest(),files=len(m['files']),bytes=sum(f['bytes'] for f in m['files']),last_upstream=up[-2:],last_terminal=terminal[-3:],last_emergency=emergency[-1],abort_addresses=[l for l in emergency if 'LIFT_ABORT pc=' in l],gpu=fatal[:8],numeric_originating_PM4_PC='not captured; recorded caller elf+0x66be3ec resolves to assert_fail_impl; elf+0x64f7750 to __wrap_abort',archive=a,end_evidence='_exit(1) in terminal.log and user-reported crash; no clean RUN_END required for finished failed test',comparison='Same liverpool.cpp:308 ProcessGraphics Unimplemented PM4 type 0, base reg:1, size:1 as both T2506 runs. Corrected coherent layout did not prevent observed failure; no proof of remaining root cause. MESA release 0xd401 follows abort.',ftp_closed=True,config_changed=False,nro_uploaded=False,disk_free_bytes={x:shutil.disk_usage(x+':/').free for x in ('C','V')})
Path('metadata/tasks/T2518/receipt.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS hashes and archived run; same observed PM4 error')
