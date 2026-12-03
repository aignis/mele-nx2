"""Bind official artifacts, provenance, ISA and restorable profiles; no network."""
from pathlib import Path
import json,hashlib,subprocess,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2533-fixed720';I=R/'out/t2533-fixed720-isa';M=W/'metadata/tasks/T2533';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
identity=json.loads((O/'identity.json').read_text());isa=json.loads((I/'receipt.json').read_text());assert isa['status']=='PASS_INCREMENTAL_ISA_ONLY'
for n,h in identity['artifacts'].items():assert sha(O/n)==h
for x in json.loads((O/'lift_overlay.o.receipt.json').read_text())['sources']+json.loads((O/'lift_overlay.o.receipt.json').read_text())['headers']:
 if x.get('origin')=='git':assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
for mode in ['Original','fixed720']:
 p=O/(mode+'.cfg');p.write_bytes((O/'tests'/(mode+'.cfg')).read_bytes())
 (O/('install-'+mode+'.json')).write_text(json.dumps(dict(files=[dict(local=p.name,remote='/me1/overlay.cfg',sha256=sha(p))]),indent=2)+'\n')
r=dict(task='T2533',status='READY_SINGLE_REVIEW_NO_FTP',base='506238816c9fae32768354fa0b1a5591f562cff0',inputs=['8ee49a7bb3e8a4772537f0f4120d39b396cde709','979e6548b0f2af91ca38bc889dfa286b74909474'],artifacts={n:dict(path=str(O/n),sha256=h,bytes=(O/n).stat().st_size) for n,h in identity['artifacts'].items()},overlay_object_sha256=sha(O/'lift_overlay.o'),compile_receipt_sha256=sha(O/'lift_overlay.o.receipt.json'),preflight_sha256=sha(O/'preflight.json'),isa_receipt_sha256=sha(I/'receipt.json'),qemu=json.loads((O/'tests/qemu.json').read_text()),profiles={mode:dict(path=str(O/(mode+'.cfg')),sha256=sha(O/(mode+'.cfg')),install=str(O/('install-'+mode+'.json'))) for mode in ['Original','fixed720']},limits=['Exact F4 inputs except lift_overlay.o; no 2.2','Inherited objects conserved by hash, not new source-to-object accreditation','Host functional tests previously approved; not repeated for CRLF normalization','QEMU platform stubs and synthetic fixture; physical resolution/performance unmeasured','Original restores canonical profile, not unrelated prior settings; exit game and restart for boot resolution','No FTP or SD configuration changes'],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(M/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');(M/'isa.json').write_bytes((I/'receipt.json').read_bytes());print(json.dumps(r['artifacts']))
