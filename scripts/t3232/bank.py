"""Repeat real-session/concurrent-worker bank with selected candidate and IO fault."""
from pathlib import Path
import subprocess,json,os,time
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3232';src=(W/'scripts/t3227/bank.py').read_text();src=src.replace('out/t3227','out/t3232/bank').replace('/tmp/me1-build/t3227','/tmp/me1-build/t3232-bank')
src=src.replace("2d536466:","bbdcfd6e:")
point="p=O/'session-runner.py'"
src=src.replace(point,'''s=s.replace("out/t3216/T3158-T3216-ME1.nro","out/t3232/T3158-T3232-ME1.nro").replace("R/'out/t3216/link-selection.json'","R/'out/t3232/link-selection.json'")
s=s.replace('2d536466:','bbdcfd6e:')
'''+point)
fault='''
helper=S/'runtime/switch/source/lift_capture_exit.c';h=helper.read_text();h=h.replace('f=fopen(path,mode);','if(getenv("T3232_FRAME_FULL") && strstr(path,"frame-cpu-waits"))f=fopen("/dev/full","w");else f=fopen(path,mode);');helper.write_text(h)
'''
src=src.replace('s=s.replace("fixture.write_text(body)', 'insert+='+repr(fault)+'\ns=s.replace("fixture.write_text(body)')
# Keep module path in worktree for skill/source lookup.
exec(compile(src,'T3232 joined worker bank','exec'),dict(__file__=str(W/'scripts/t3227/bank.py'),__name__='__main__'))
base=(W/'scripts/t3225/read.py').read_text().replace('out/t3225','out/t3232/bank').replace('out/t3216/T3158-T3216-ME1.nro','out/t3232/T3158-T3232-ME1.nro');exec(compile(base,'candidate-reader','exec'),dict(__file__=str(W/'scripts/t3225/read.py'),__name__='__main__'))
# All producer files of the failure case remain as written; no repaired trace.
run=O/('frame-failure-'+str(time.time_ns()));run.mkdir();env=dict(os.environ,T3232_FRAME_FULL='1');p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu','/tmp/me1-build/t3232-bank/bank/trigger','framefail'],cwd=run,env=env,capture_output=True,text=True);(run/'bank.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:];assert 'Captura incompleta' in p.stdout+p.stderr and 'Captura guardada - 3/3'not in p.stdout+p.stderr;assert 'FRAME CPU WAITS WRITE FAILED' in p.stdout+p.stderr
(O/'failure-result.json').write_text(json.dumps(dict(status='PASS_FRAME_IO_FAILURE_PREVENTS_SAVED',run=str(run),fault='helper fopen redirected to /dev/full only for frame-cpu-waits; actual frame writer flush/close and error propagation',NRO_executed=False),indent=2));print('PASS eight writers: frame IO fault prevents Saved')


import hashlib
source=Path('/tmp/me1-build/t3232-bank/bank-source/runtime/switch/source/t3187_frame.cpp');body=source.read_text();sel=json.loads((O/'link-selection.json').read_text());rec=json.loads(Path(next(r for r in sel['objects']if r['member']=='t3187_frame.o')['receipt']).read_text());digest=hashlib.sha256(source.read_bytes()).hexdigest();assert digest==rec['sources'][0]['git_blob_sha256'];assert all(x in body for x in ['binding_role','lift_frame_lifetime_result','used<4','lift_capture_io_close(f)']);(O/'compiled-collector-check.json').write_text(json.dumps(dict(source=str(source),sha256=digest,selected_source_sha256=rec['sources'][0]['git_blob_sha256'],match=True,required_API_and_four_cuts=True),indent=2))
