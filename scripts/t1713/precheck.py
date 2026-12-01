from pathlib import Path
import hashlib,json,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/136-profile-owner-upload';O.mkdir(exist_ok=True);D=R/'out/136-profile-owner-prepared'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((D/'verification.json').read_text());isa=json.loads((D/'isa-final.json').read_text());review=(D/'review-final.txt').read_text(errors='replace');instructions=O/'overlay-effective.c';text=instructions.read_text()
assert 'OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS' in text and 'duration_s=45' in text
steps=['Llegar a Normandy y comprobar PF ARMED antes de marcar; si no, conservar estado y motivo.', 'Mantener ZL + ZR + Minus un segundo; seleccionar Marcar Normandy 45 s con abajo (tres pulsaciones desde HUD inicial) y pulsar A.', 'Comprobar PF RUN; B cierra overlay. Captura de 45 segundos a 100 Hz; esperar cierre y conservar motivo si falla.', 'mark=ACCEPT, ARMED o DONE no acreditan captura: verificar fichero persistido, muestras, propietarios, ventana y diccionario 136. No acredita diez minutos ni resolucion del crash.']
assert isa['status']=='PASS_ISA_ONLY'
for name,a in v['artifacts'].items():
 p=R/a['path'];assert sha(p)==a['sha256']==isa['hashes_final'][name];assert p.stat().st_size==a['bytes']
for name in ['nro','elf_final']:assert v['artifacts'][name]['sha256'] in review
assert v['artifacts']['nro']['sha256']=='8e40771d24cd65658c1366c024bda03e028bbe24cdb38c2124720e3caa5b45b8'
assert v['artifacts']['nro']['bytes']==189620280
a=v['artifacts']['nro'];(O/'upload-manifest.json').write_text(json.dumps(dict(files=[dict(local=str((R/a['path']).resolve()),remote='/switch/136-profile-owner-fixed-on133-ME1.nro',sha256=a['sha256'],bytes=a['bytes'])]),indent=2)+'\n')
r=dict(task='T1713 (subida perfil 136)',status='PASS_IDENTITIES',artifacts=v['artifacts'],verification_sha256=sha(D/'verification.json'),review_sha256=sha(D/'review-final.txt'),isa_sha256=sha(D/'isa-final.json'),instructions_path='out/cached-upload-on133/overlay-instructions.txt',instructions_sha256=sha(instructions),off_on_steps=steps,global_provenance='NOT_ACCREDITED_INHERITED_HASH_ONLY',diagnostic_delivery_authorized=True,physical_validation=False,limitations=['Capture requires persisted samples and verified ownership/window; no crash resolution attribution'])
(O/'identity-precheck.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS: all artifact hashes match verification, ISA and review identities; effective profile instructions checked')
