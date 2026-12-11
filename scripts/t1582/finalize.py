from pathlib import Path
import hashlib,json,subprocess,shutil,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared');R=Path('/home/icasula/e2-t1582-compose133');T='133-savedata-names-ME1'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(4194304),b''):h.update(x)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def dump(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def elf_id(p):
 b=Path(p).read_bytes();off=struct.unpack_from('<Q',b,40)[0];z,n,idx=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];st=ss[idx];strings=b[st[4]:st[4]+st[5]]
 for s in ss:
  name=strings[s[0]:strings.index(0,s[0])].decode()
  if name!='.note.gnu.build-id':continue
  no,sz,kind=struct.unpack_from('<III',b,s[4]);start=s[4]+12;assert kind==3 and b[start:start+no].rstrip(b'\0')==b'GNU';at=start+(no+3)//4*4;return b[at:at+sz]
 raise ValueError('GNU build-id note missing')
i=read(O/'identity-effective.json');base=read(O.parent/'131-work-prepared/receipt.json')
assert read(O/'effective-controls.json')['status']=='PASS'
assert set(i['changed_runtime'])=={'lift_savedata.o'}
assert all(i[k]==base[k] for k in ('corpus','effective_archives','configs'))
header=(O/(T+'.nro')).read_bytes()[0x40:0x60];note=elf_id(O/(T+'-nx2.elf'));assert note==elf_id(O/(T+'.elf')) and header==note.ljust(32,b'\0')
dump('build-id-proof.json',dict(status='PASS',build_id=header[:16].hex(),gnu_build_id=note.hex(),header_32=header.hex(),nro_sha256=i['NRO']['sha256']))
c=O/'credited-evidence';c.mkdir(exist_ok=True)
p=O.parent/'savedata-name-contract-fixed'
for name in ('results.json','name-proof.json','persisted-inventory.json','RECIPE.txt'):
 shutil.copy2(p/name,c/name)
for name in ('results.json','persisted-inventory.json'):
 shutil.copy2(p/'sanitized'/name,c/('sanitized-'+name))
assert all(v['rc']==0 for v in read(p/'results.json'))
assert all(v['rc']==0 for v in read(p/'sanitized/results.json'))
assert (O/'source/lift_savedata.c').read_text()==(p/'lift_savedata.c').read_text()
i.update(composition_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),controls=read(O/'effective-controls.json'),qemu=dict(credited_from='out/131-work-prepared/receipt.json',evidence=base['qemu'],repeated=False),delta_controls='PASS accredited name-contract bank and ASan/UBSan; source exact match',limitations='Synthetic payloads and original reader/name helpers; no original complete writer, career deserialization or Horizon validation',status='LINK CHECK_NRO ELF_TO_NRO CONTROLS PASS; REVIEW ISA PENDING')
for k in ('provider_receipt_sha256','replaced_provider','checks','build_id_source'):i.pop(k,None)
dump('identity-effective.json',i);dump('receipt.json',i)
(O/'RECIPE.txt').write_text('T1582 (contrato de nombres). Entrega '+str(O)+'\nBase 131 exacto + delta 52e615d0; solo lift_savedata.o recompilado con receta Switch del proveedor.\nCPU, 65 objetos runtime, driver, runtime, argumentos y configuracion conservados por hash.\nReproducir scripts/t1582/compose.py, controls.py y finalize.py desde e2/t1582-compose133; enlace limpio requerido.\nPASS enlace limpio, check_nro, ELF final a NRO exacto y controles efectivos. Banco de nombres y sanitizers acreditados reutilizados; QEMU del 131 acreditado, sin duplicar.\nELF final: '+T+'-nx2.elf. Revision e ISA pendientes; sin FTP.\n')
(O/'SHA256SUMS').write_text(''.join(sha(p)+'  '+str(p.relative_to(O))+'\n' for p in sorted(O.rglob('*')) if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts))
print('FINAL PASS',i['NRO'])
