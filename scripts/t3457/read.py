"""Read immutable T3457 originals with final NRO/session/mark binding."""
import json
from pathlib import Path
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t3457')
id=json.loads((O/'bank-identity.json').read_text())
s=(W/'scripts/t3453/read.py').read_text().replace("O=Path('/mnt/v/masseffect/me1-sw2/out/t3453')","O=Path('/mnt/v/masseffect/me1-sw2/out/t3457')")
s=s.replace("build='1'*32,run='2'*32,","build="+repr(id['build'])+",run="+repr(id['run'])+",nro="+repr(id['nro'])+",nro_sha256="+repr(id['nro_sha256'])+",")
s=s.replace("assert not full['complete'] and not full['acquisition_control']['eligible']","assert not full['complete'];assert full['acquisition_control']['eligible']==(case['reason']=='complete'),full['acquisition_control']")
s=s.replace("assert full['acquisition_control']['status']=='success'","assert full['acquisition_control']['status']=='success';assert full['core_complete'],full['issues'];assert full['clock_coverage'],full['issues'];assert full['acquisition_control']['identity_verified']")
s=s.replace("NRO identity and physical/renderer evidence remain unbound","Final NRO identity configured before publication; controlled OS/GPU; physical evidence unobserved")
s=s.replace("'final NRO binding (E2 composition)',","")
s=s.replace("PASS_PRESENTATION_AND_OFF_ORIGINALS_FINAL_NRO_BINDING_PENDING","PASS_FINAL_IDENTITY_ORIGINALS_AND_READER_PARTIAL_PHYSICAL")
s=s.replace("no fabricated NRO identity or successful renderer/OFF fixture supplied","final NRO identity supplied before publication; controlled OS/GPU and fixture pixels")
exec(compile(s,'T3453-reader-reused','exec'),dict(__file__=str(W/'scripts/t3457/read.py')))
