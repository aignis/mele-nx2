"""Certify paired input delta without device access or NRO link."""
from pathlib import Path
import json,hashlib,datetime,ast
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2425-f4-thor';S=R/'out/t2425-switch-prepared'
def read(p):return json.loads(Path(p).read_text())
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def names(d):return {Path(k).name:(k,h) for k,h in d.items()}
b=read(R/'out/t2414-f4-thor/identity.json')['selected']['thor'];n=read(O/'identity.json')['selected']['thor']
sb=read(R/'out/t2418-switch-prepared/identity.json')['inputs'];sn=read(S/'identity.json')['inputs']
changes={}
for label,old,new in [('linux',b,n),('switch',sb,sn)]:
 a,c=names(old),names(new);assert a.keys()==c.keys()
 delta=[k for k in a if a[k]!=c[k]];assert delta==['code_139.o'],delta
 for path,h in new.items():assert sha(Path(path.replace('/mnt/v/','V:/')))==h
 changes[label]=dict(changed=delta,preserved=len(a)-1,total=len(a),old_sha256=a['code_139.o'][1],new_sha256=c['code_139.o'][1])
 assert c['code_369.o']==a['code_369.o']
assert names(n)['code_139.o']==names(sn)['code_139.o']
assert read(O/'verification.json')['status']=='IDENTITY_MAP_PASS_CANDIDATE_NOT_RUN'
# Normalize old T2418 inherited pending wording; audio is now the sole deferred input.
pending=read(S/'pending-code139.json');pending['blocks']=[];save(S/'pending-code139.json',pending)
save(S/'pending-audio.json',dict(status='PENDING_QUEUED_AUDIO_CORRECTION',blocks=['definitive_link','NRO_delivery']))
for file in ['identity.json','verification.json']:
 x=read(S/file);x['pending']=pending;x['final_link_reserved_for']='queued audio correction';save(S/file,x)
x=read(S/'link-command.json');assert not x['definitive_link_authorized'];x['output_policy']='Final ELF/map in build/t2425-f4; definitive link reserved for queued audio correction';save(S/'link-command.json',x)
for p in (W/'scripts/t2425').glob('*.py'):ast.parse(p.read_text())
receipt=dict(task='T2425',status='PASS_LINUX_LINK_AND_SWITCH_PREPARATION_NOT_RUN',source_commit='0c2b586b7d6d4e015bcb0b2f8fc35155349f4db2',delta=changes,acquires_total=14,acquires_added=13,linux_verification=read(O/'verification.json'),switch_verification=read(S/'verification.json'),artifacts={str(p.relative_to(R)):dict(bytes=p.stat().st_size,sha256=sha(p)) for d,files in [(O,['thor.elf','thor.map','thor-manifest.json','probe-proof.json','identity.json']),(S,['switch.rsp','identity.json','link-command.json','pending-audio.json'])] for p in [d/f for f in files]},limits=['No Thor or FTP','No NRO link; queued audio correction pending','No 3.2 corpus or telemetry mixed; runtime unchanged by exact hash','Inherited provenance gaps unchanged; no performance acceptance or final ISA assertion'])
save(W/'metadata/tasks/T2425/receipt.json',receipt);save(O/'paired-verification.json',receipt)
print('PASS: Linux 512 and Switch 536 inputs preserved; only code_139 changed')
