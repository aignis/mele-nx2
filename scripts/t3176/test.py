"""Run after tests/t3173/run.py; use its extracted actual production closers."""
import hashlib,json,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3176';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3176');B.mkdir(parents=True,exist_ok=True)
receipt=Path(json.loads((R/'out/t3173/latest.json').read_text())['receipt']);bank=json.loads(receipt.read_text());src=W/'runtime/switch/source';cases=[]
cmd=['cc','-std=c11','-D_POSIX_C_SOURCE=200809L','-I'+str(src),'-I'+str(receipt.parent),str(W/'scripts/t3176/late_sync.c'),str(receipt.parent/'exit.o'),'-Wl,--wrap=fsync','-o',str(B/'late-sync')]
p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
for earlier in ('0','1'):
    p=subprocess.run([str(B/'late-sync'),earlier],capture_output=True,text=True);assert p.returncode==0,p.stderr;cases.append(dict(earlier_error=earlier=='1',stdout=p.stdout))
empty=json.loads((receipt.parent/'empty.segments.json').read_text());assert empty['loss'] and empty['reason']=='no_CP_observations' and empty['segments']==[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
result=dict(task='T3176',status='PASS_SOURCE_WRITERS_CLOSERS_LATE_SYNC',bank_receipt=str(receipt),bank_sha256=sha(receipt),empty_segments=empty,late_sync=cases,source_hashes={p:sha(src/p) for p in ('lift_capture_exit.c','lift_nro_io.c','lift_overlay.c','lift_session.c','runtime_lift.c','t2736/segments.inc')},limits=['Capture completion stays closed; late EIO changes in-memory result to ERROR, or preserves earlier ENOSPC.','Exit poll remains true after late error; final HUD acknowledgement is not reset. No guarantee of redrawn or persisted late error.','Final E3 HUD, additional streams, NRO and launcher return still pending.'])
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
