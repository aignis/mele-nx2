"""Run real T3453 producers with final NRO identity supplied before publication.
This is the controlled ARM64 producer bank, never execution of the final NRO.
"""
import os,json,hashlib
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3457')
nro=O/'T3457-JOINT-ME1.nro';build=nro.read_bytes()[64:80].hex()
run=hashlib.sha256((hashlib.sha256(nro.read_bytes()).hexdigest()+':T3457 controlled bank').encode()).hexdigest()[:32]
os.environ.update(T3457_BUILD=build,T3457_RUN=run)
(O/'bank-identity.json').write_text(json.dumps(dict(build=build,run=run,nro=str(nro),nro_sha256=hashlib.sha256(nro.read_bytes()).hexdigest(),marker=dict(tramo=1,timestamp_ns=1000000000),scope='Identity configured before original publication; controlled producer executable, not NRO execution'),indent=2))
s=(W/'scripts/t3453/bank.py').read_text().replace("O=R/'out/t3453/producer'","O=R/'out/t3457/producer'").replace("B=Path('/tmp/me1-build/t3453/producer')","B=Path('/tmp/me1-build/t3457/producer')").replace("'entrega/3453-producer-wiring'","'e2/t3457-acquisition'")
s=s.replace("'scripts/t3453/producer.cpp'","'scripts/t3457/producer.cpp'")
exec(compile(s,'T3453-bank-reused','exec'),dict(__file__=str(W/'scripts/t3457/bank.py')))
