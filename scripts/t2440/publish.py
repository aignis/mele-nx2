"""Seal completed F4 final ISA evidence to exact NRO bytes; never changes candidate."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2440-f4-final-isa');sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def win(p):return Path(p.replace('/mnt/v/','V:/'))
r=read(O/'receipt.json');assert r['status']=='PASS_FINAL_ISA_BINDING' and r['task']=='T2440'
c=read(Path(__file__).with_name('config.json'))
ub=read(O/'unrelocated-bytes.json');assert ub['status']=='PASS' and ub['elf_sha256']==r['artifacts']['elf']
r['evidence']['unrelocated-bytes.json']=sha(O/'unrelocated-bytes.json')
dr=read(O/'resolved-data-relocations.json');assert dr['status']=='PASS' and dr['error_count']==0
r['evidence']['resolved-data-relocations.json']=sha(O/'resolved-data-relocations.json')
r['data_relocations']=dr['relocations']
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n')
for k,h in r['artifacts'].items():assert sha(win(c[k]))==h
assert sha(win(c['nro']))==r['NRO_sha256']
for n,h in r['evidence'].items():assert sha(O/n)==h
for p,h in r['object_receipts'].items():assert sha(win(p))==h
rr=read(O/'resolved-relocations.json');assert rr['status']=='PASS' and rr['error_count']==0
assert rr['types']['549']==1 and rr['types']['551']==1
assert r['dispatch_tls']['resolved_tprel']==r['dispatch_tls']['expected_tprel']
assert r['dispatch_tls']['elf_sha256']==r['artifacts']['elf']
assert r['dispatch_tls']['map_sha256']==r['artifacts']['map']
proof=read(W/'metadata/tasks/T2431/receipt.json')
for n,h in proof['evidence'].items():assert sha(Path('V:/masseffect/me1-sw2/out/t2431-dispatch')/n)==h
commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();tools={}
for folder in ['t2437','t2440']:
 for p in (W/'scripts'/folder).iterdir():
  if p.is_file():
   blob=subprocess.check_output(['git','show',commit+':'+p.relative_to(W).as_posix()]);assert blob==p.read_bytes().replace(b'\r\n',b'\n');tools[p.relative_to(W).as_posix()]=hashlib.sha256(blob).hexdigest()
d=dict(task='T2440',status='PASS_ISA_ONLY_INCREMENTAL_FINAL_BINDING',NRO='out/t2438-f4-switch/F4-ME1.nro',NRO_sha256=r['NRO_sha256'],recipe_commit=commit,recipes_blob_sha256=tools,evidence='out/t2440-f4-final-isa',receipt_sha256=sha(O/'receipt.json'),inputs=r['inputs'],changed_inputs=r['changed_inputs'],relocations=rr['relocations']+dr['relocations'],executable_relocations=rr['relocations'],data_relocations=dr['relocations'],relocation_types={**rr['types'],**dr['types']},resolved_veneers=rr['resolved_veneers'],exact_unrelocated_executable_bytes=ub['exact_executable_bytes'],relocated_executable_bytes=ub['relocated_bytes_checked_separately'],dispatch_tls=r['dispatch_tls'],T2431_commit='dcfad71e177f64a55b2804869c522dcfbef0d42a',T2431_receipt_sha256=sha(W/'metadata/tasks/T2431/receipt.json'),limits=['ISA binding only; inherited source-to-object provenance gaps unchanged','No game execution, physical weak-memory proof or performance acceptance','Single-review and Thor gates remain separate'],space_free_bytes={x:shutil.disk_usage(x+':/').free for x in ['C','V']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
p=W/'metadata/tasks/T2440/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(d,indent=2))
