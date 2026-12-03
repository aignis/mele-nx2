"""Offline regression: typed R3 rows, absent metrics, sampler tick and crash bytes."""
import hashlib,json,tempfile
from pathlib import Path
import extract
assert extract.parse_r3('R3_COUNTERS reserve=7 release=2 rc=-2 addr=0x10')['fields']==dict(reserve=7,release=2,rc=-2,addr=16)
assert extract.parse_r3('R3_OBJECT name=buffer live=4')['fields']['name']=='buffer'
assert extract.parse_r3('ordinary text') is None
with tempfile.TemporaryDirectory() as d:
    t=Path(d);build='a'*32;run='b'*32;remote='/me1/runs/'+build+'/'+run+'/'
    content={'session.partial':('build='+build+' run='+run).encode(),
      't8-telemetry.log':b'tick=1000 SAMPLER seq=1 valid=1 frames=10 F_ns=100000000 cpu_main_ms=40 cpu_cp_ms=30 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 T63 tick=2\ntick=2000 SAMPLER seq=2 valid=1 frames=30 F_ns=300000000 cpu_main_ms=45 cpu_cp_ms=35 clk_cpu_mhz=998 clk_gpu_mhz=1007 clk_emc_mhz=3200 T63 tick=999\nR3_COUNTERS reserve=7 release=2 rc=-2\nR3_OBJECT name=buffer live=4\n',
      'crash.bin':b'\x00\xffpartial-crash'}
    records=[]
    for name,data in content.items():
        p=t/name;p.write_bytes(data);records.append(dict(local=str(p),remote=remote+name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),complete=True,verified=True))
    m=t/'manifest.json';m.write_text(json.dumps(dict(complete=True,files=records)))
    target=t/'analysis.json';extract.reduce(m,target);j=json.loads(target.read_text());s=j['sessions'][0]
    assert s['R3_COUNTERS'][0]['fields']['rc']==-2 and s['R3_OBJECT'][0]['fields']['live']==4
    assert s['reservation_total'] is None and s['minus2_event_total'] is None
    assert s['views'][0]['sample_windows'][0]['sampler_frames_per_second']==20
    assert s['views'][0]['sampler_wait_buckets_ms']['cpu_main_ms']['n']==2
    (t/'crash.bin').write_bytes(b'changed')
    try:extract.reduce(m,t/'bad.json');raise RuntimeError('corruption accepted')
    except Exception as error:
        assert not isinstance(error,RuntimeError)
print('PASS R3 typed fields, partial crash verification, header tick FPS, principal/CP buckets, unavailable totals and corrupt-file rejection; NO FTP')
