from pathlib import Path
import hashlib,json,datetime
R=Path('V:/masseffect/me1-sw2');O=R/'out/135-cached-upload-upload';O.mkdir(exist_ok=True);D=R/'out/135-cached-upload-prepared'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((D/'verification.json').read_text());isa=json.loads((D/'isa-final.json').read_text());review=(D/'review-final.txt').read_text(errors='replace');instructions=R/'out/cached-upload-on133/overlay-instructions.txt';text=instructions.read_text()
assert isa['status']=='PASS_ISA_ONLY'
for name,a in v['artifacts'].items():
 p=R/a['path'];assert sha(p)==a['sha256']==isa['hashes_final'][name];assert p.stat().st_size==a['bytes']
for name in ['nro','elf_final']:assert v['artifacts'][name]['sha256'] in review
assert v['artifacts']['nro']['sha256']=='edd9df4253525493658e1284697057abbf2f3b18f9b3835d195d73ca38596cf5'
assert v['artifacts']['nro']['bytes']==189648952
for phrase in ['OFF default at each process launch','Left/right toggles; A freezes','exit and relaunch same NRO, choose ON','No SD config edit or persistence']:assert phrase in text
steps=['Abrir 135-cached-upload-on133-ME1.nro: cada proceso comienza en OFF.','OFF: mantener OFF en el selector (izquierda/derecha alternan) y pulsar A para confirmar y congelar antes de iniciar renderer/guest.','ON: salir, volver a abrir exactamente el mismo NRO, elegir ON con izquierda/derecha y pulsar A; repetir el recorrido comparable.','No editar configuracion SD: la eleccion no persiste y no puede cambiarse durante la ejecucion.','Consultar CACHED_CONFIG y CACHED_WINDOW en el log del run; primera ventana o delta sin frames figura UNKNOWN. MiB/frame cuenta solo staging realmente leido por XXH3, tambien en OFF.']
a=v['artifacts']['nro'];(O/'upload-manifest.json').write_text(json.dumps(dict(files=[dict(local=str((R/a['path']).resolve()),remote='/switch/135-cached-upload-on133-ME1.nro',sha256=a['sha256'],bytes=a['bytes'])]),indent=2)+'\n')
r=dict(task='T1709 (subida cached 135)',status='PASS_IDENTITIES',artifacts=v['artifacts'],verification_sha256=sha(D/'verification.json'),review_sha256=sha(D/'review-final.txt'),isa_sha256=sha(D/'isa-final.json'),instructions_path='out/cached-upload-on133/overlay-instructions.txt',instructions_sha256=sha(instructions),off_on_steps=steps,global_provenance='NOT_ACCREDITED_INHERITED_HASH_ONLY',diagnostic_delivery_authorized=True,physical_validation=False,limitations=['ON adds lazy 16 MiB ring; no exclusive attribution to cache','Download invalidation defect unchanged'])
(O/'identity-precheck.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS: all artifact hashes match verification, ISA and review identities; OFF/ON instructions checked')
