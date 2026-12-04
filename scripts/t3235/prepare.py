"""Bind T3201 local batch to T3232, leaving release gates pending; no FTP."""
import hashlib,json
from pathlib import Path
out=Path('out/t3235');out.mkdir(parents=True,exist_ok=True)
nro=Path('out/t3232/T3158-T3232-ME1.nro').resolve();expected='6aa0dcba25e0b43d13c5fc94bda47e8355467a3472d1f1ed43674b5450fcb0e3'
h=hashlib.sha256()
with nro.open('rb') as f:
 for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
assert h.hexdigest()==expected
size=nro.stat().st_size;delivery=json.loads(Path('out/t3232/delivery.json').read_text());assert any(x['sha256']==expected and x['bytes']==size for x in delivery['files'])
tool=Path('out/t3201/sw2_ftp');assert hashlib.sha256(tool.read_bytes()).hexdigest()=='a3718f1c5c12fb9a1d0eb4a19d0c0af3e32ae9f6a6f44f023192bbea681a498b'
guidepath=Path('out/t3159/GUIA-T3159.borrador.txt');guide=guidepath.read_text(encoding='utf-8');guide=guide.replace('NRO: [PENDIENTE E2: nombre, SHA256 y SIZE del candidato conjunto validado].','NRO local: '+str(nro)+'; SHA256 '+expected+'; SIZE '+str(size)+'. Destino previsto /switch/'+nro.name+'.')
guide=guide.replace('Restaurar bytes originales o ausencia de todos los marcadores y cerrar FTP.','Conservar la configuracion de captura hasta terminar la primera ejecucion y verificar su recogida. Despues aplicar la transicion OFF indicada abajo; restaurar originales al terminar ambos runs OFF y cerrar FTP.')
guide=guide.replace('Nombre, textos de indicador, inventario de streams y marcadores nuevos siguen reservados para confirmacion E2/E3.','NRO T3232 identificado; dictamen de revision, ISA e imagenes T3231 vinculadas a SHA 6aa0dcba pendientes. Textos del indicador, inventario final, marcadores de activacion y lector siguen sujetos a validacion del conjunto. NO SUBIR este borrador.')
guidepath.write_text(guide,encoding='utf-8');Path('out/t3201/GUIA-T3159.borrador.txt').write_text(guide,encoding='utf-8')
prep_path=Path('out/t3201/preparation.json');prep=json.loads(prep_path.read_text());(out/'previous-preparation.json').write_text(json.dumps(prep,indent=2));prep.update(updated_by='T3235',status='WAITING_T3232_REVIEW_ISA_IMAGES',guide_sha256=hashlib.sha256(guidepath.read_bytes()).hexdigest(),candidate=dict(path=str(nro),sha256=expected,bytes=size,remote='/switch/'+nro.name),bank=dict(path='out/t3232/bank-result.json',scope='QEMU producer modules; scene/GPU/SDK mocked, no full NRO session'),E3_T3231=dict(nro=str(nro),elf=str(Path('out/t3232/switch-nx2.elf').resolve()),sha256=expected));prep['gates'].update(final_nro_path=str(nro),final_sha256=expected,check_nro=dict(status=delivery['status'],evidence='out/t3232/check_nro.log'),review=None,isa=None,legible_hud_image=None,final_guide=None);prep_path.write_text(json.dumps(prep,indent=2));(out/'receipt.json').write_text(json.dumps(prep,indent=2));print('PASS local NRO',expected[:8],size,'guide',prep['guide_sha256'][:8])
