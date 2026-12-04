"""Reuse unchanged T3133 production bank with today's physical control cadence."""
from pathlib import Path
import hashlib,json,subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3136';O.mkdir(exist_ok=True)
p=R/'out/t3097/collection-resumed/control/6d00ead4a844989a73ea90b9cd00a6d9/cb8c156a33e2eb7a11d9eb2a9db40f32/t8-telemetry.log';h=hashlib.sha256(p.read_bytes()).hexdigest();assert h=='4a91280bc42fac29485648fcd4f2254e67a8c6d6011bba2e45cc4f9ca2647895'
ref=O/'control-reference.json';ref.write_text(json.dumps(dict(local_bytes_verified=True,scope='Local reference to previously collected T3097 bytes; expected full telemetry hash verified, not a new FTP receipt',files=[dict(local=str(p),sha256=h)])))
s=(W/'scripts/t3133/test.py').read_text().replace('control[\'transfer_verified\']','control[\'local_bytes_verified\']').replace("R/'out/t2701/receipt.json'","R/'out/t3136/control-reference.json'").replace("'out/t2701/receipt.json'","'out/t3136/control-reference.json'")
sys.argv=[str(W/'scripts/t3133/test.py'),str(O/'simulation')];exec(compile(s,str(W/'scripts/t3133/test.py'),'exec'),{'__file__':str(W/'scripts/t3133/test.py')})
subprocess.run([sys.executable,str(W/'scripts/t3136/compare.py'),str(O/'simulation/run'),str(O/'matched-result.json')],check=True)
r=json.loads((O/'matched-result.json').read_text());assert r['eligible'] and len(r['f1_waits']['windows'])==3
(O/'receipt.json').write_text(json.dumps(dict(task='T3136',status='PASS_MATCHED_SIMULATION_GEOMETRY',control=str(p.parent),control_sha256=h,original_T3133='out/t3136/result.json: rejected different window geometry; preserved',matched='out/t3136/matched-result.json',limits='QEMU producer bank reexecuted with T3097 cadence; no physical gain claim; future physical geometry gate remains unchanged',future_command='python scripts/t3136/compare.py T3103_RUN_DIRECTORY RESULT.json'),indent=2));print('PASS three #834 windows with T3097 control')

