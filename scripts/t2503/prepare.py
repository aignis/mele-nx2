"""Bind existing F4-22 gates and prepare upload; never connects or changes binaries."""
import hashlib,json,datetime,shutil
from pathlib import Path
ROOT=Path('V:/masseffect/me1-sw2')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
def read(p): return json.loads(Path(p).read_text())
checked=[]
def check(p,want):
 got=sha(p); assert got==want,(str(p),got,want)
 checked.append({'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':got})
isa=read('metadata/tasks/T2499/receipt.json')
for name,digest in isa['candidate'].items(): check(ROOT/'out/t2495-compose22/switch'/name,digest)
for name,digest in isa['evidence'].items(): check(ROOT/'out/t2499-22-isa'/name,digest)
thor=read('metadata/tasks/T2500/viability.json')
for group in ('artifacts','inventory'):
 for item in thor.get(group,[]): check(ROOT/item['path'],item['sha256'])
f4=read('metadata/tasks/T2471/ftp.json')
check(Path(f4['source']),f4['sha256'])
qemu=read('metadata/tasks/T2495/qemu-gate.json')
assert qemu['corrected_counts']==dict(nt=8,batches=66,Lost=0,probes=0,Attempts=156,Reserved=156)
receipt=dict(task='T2503',status='PREPARED_AWAITING_FINAL_REVIEW_NO_FTP',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 candidate=checked[3],remote='/switch/F4-22-ME1.nro',reference=dict(local=f4['source'],remote=f4['remote'],bytes=f4['bytes'],sha256=f4['sha256']),
 gates=dict(isa_commit='e4a7eae4838f7facaac4e88207a3352d350b4e3c',thor_commit='c806cdf72020ca372e3cc9b66d24ff170b798721',qemu_commit='717e82b4e03d6dd9e9194c1afef0a7112f93c408',qemu_receipt='metadata/tasks/T2495/qemu-gate.json',qemu_receipt_sha256=sha(Path('metadata/tasks/T2495/qemu-gate.json')),check_nro_receipt='metadata/tasks/T2495/verification.json',final_review='PENDING'),
 verified=checked,production_changed=False,binaries_changed=False,physical_overlap_accredited=False,optional_T2501_excluded=True,
 instructions=[
 'Conservar 133 y F4-ME1.nro; abrir F4-22-ME1.nro como candidata. No cambiar configuraciones entre referencias.',
 'Usar Original 1920x1080 y relojes 998/1007/3200 MHz; comprobar overlay primario/respaldo ok=0 errno22 como F4; no comparar con fixed720.',
 'Restaurar el mismo guardado y la misma vista cargada; estabilizar 30 s y recoger 3 ventanas de 60 s por NRO.',
 'Comparar correccion visual, estabilidad, CPU/memoria y SubmitFlip/s con dispersion; conservar runs separados por build.',
 'Este objeto tiene trazas TID/ticket OFF: no acredita solape fisico ni aceptacion de 2.2. Thor no aplica al renderer; T2501 ira separada si cambia objeto.'
 ],disk_free_bytes={d:shutil.disk_usage(d+':/').free for d in ('C','V')})
p=Path('metadata/tasks/T2503/package.json');p.write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS existing artifact hashes:',len(checked),'candidate bytes:',receipt['candidate']['bytes'])
