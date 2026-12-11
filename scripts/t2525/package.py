"""Bind ISA evidence and prepare a review-gated FTP package; no network."""
from pathlib import Path
import hashlib,json,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2525-ticket22-isa';M=W/'metadata/tasks/T2525'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
a=read(O/'receipt.json');assert a['status']=='PASS_INCREMENTAL_ISA_ONLY'
nro=R/'out/t2519-ticket22/switch/F4-22-ticket-ME1.nro';elf=nro.parent/'switch-nx2.elf'
assert sha(nro)==a['candidate'][nro.name]=='792f7dfa2980e7381fae74c0a9203c2dfb58e99014b770cf04e3516679221303'
assert sha(elf)==a['candidate'][elf.name]=='a877ffdee35c81f7952c22c0545e78d3f7393933b4db2c393ca6d1c5e5a87e11'
assert nro.stat().st_size==122691640
M.mkdir(parents=True,exist_ok=True)
receipt=dict(task='T2525',status=a['status'],recipe='scripts/t2525/audit.py',recipe_sha256=sha(W/'scripts/t2525/audit.py'),receipt_path='out/t2525-ticket22-isa/receipt.json',receipt_sha256=sha(O/'receipt.json'),candidate=a['candidate'],object_sha256=a['object_sha256'],limits=a['limits'])
(M/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
p=dict(task='T2525',status='READY_PENDING_UNIQUE_REVIEW',candidate=dict(local=str(nro),remote='/switch/'+nro.name,bytes=nro.stat().st_size,sha256=sha(nro)),diagnostic_slot=2,diagnostic_limit=2,review=dict(status='PENDING',required='Favorable unique review for exact T2519 final hashes'),isa=receipt,prerequisite_receipt='metadata/tasks/T2519/receipt.json',preserve=['/switch/F4-ME1.nro','/switch/133-savedata-names-ME1.nro'],archive_failed='/switch/F4-22-coherent-ME1.nro -> /switch/old/F4-22-coherent-ME1.nro (collision-safe rename)',upload_argv=['python','tools/sw2_ftp','put',str(nro),'/switch/'+nro.name,'--receipt','metadata/tasks/T2525/ftp.json','--archive-obsolete-me1','--keep-nro','F4-ME1.nro'],disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ['C','V']},ftp_opened=False)
p['instructions']=read(W/'metadata/tasks/T2516/package.json')['instructions']
p['instructions'][0]='Abrir F4-22-ticket-ME1.nro; comprobar primero imagen y que supera el cierre PM4 anterior. Si falla, detener prueba, conservar logs y volver a F4. Diagnostico2/2; sin nuevas variantes.'
(M/'package.json').write_text(json.dumps(p,indent=2)+'\n')
print('PASS ISA binding and package; FTP not opened')
