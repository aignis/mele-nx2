from pathlib import Path
import json,hashlib,subprocess,shutil,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1172-compose';S=Path('/mnt/v/masseffect/me1-sw2/out/t1172-capture');P=S.parent/'t1172-compose';B=Path('/home/icasula/e2-t1144-dispatch-journal');N='101-dispatch-capture-ME1';D=R/'runtime/switch'/('build-'+N);ELF=D/(N+'-nx2.elf');DK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads((B/'out/t1144/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
nm=subprocess.check_output([DK+'nm','-C',str(ELF)],text=True)
assert 'lift_cpp_core' not in nm and 'T1122' not in nm
for name in ['lift_session_fatal_write','lift_session_build','lift_session_run','lift_session_directory','T1141::durable_success','T1141::last_result','T1172::']:assert name in nm,name
(O/'symbol-audit.txt').write_text('\n'.join(l for l in nm.splitlines() if any(x in l for x in ['lift_session_','T1172::','T1141::'])))
receipt=json.loads((O/'input-receipt.json').read_text())
for n,h in receipt['changed_sources'].items():assert sha(S/'source'/n)==h,n
lav=json.loads((S/'lavapipe/receipt.json').read_text());assert lav['status']=='PASS' and lav['library_sha256']==receipt['library_sha256'] and lav['horizon']=='PENDING'
# Seal every actual archive referenced by the final map, including driver/runtime inputs.
mp=next(D.glob('*.map'));txt=mp.read_text();archives=sorted(set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',txt)))
payload={p:dict(bytes=Path(p).stat().st_size,sha256=sha(p)) for p in archives};assert str(O/'libshadps4_videocore_sw2.a') in payload
base_map=next((B/'runtime/switch/build-96-dispatch-journal-ME1').glob('*.map'));base_archives=sorted(set(re.findall(r'(/[^\s()]+\.a)(?:\(|\s)',base_map.read_text())))
assert set(archives)-{str(O/'libshadps4_videocore_sw2.a')}==set(base_archives)-{str(B/'out/t1144/libshadps4_videocore_sw2.a')}
assert sha(B/'out/t1144/libshadps4_videocore_sw2.a')==receipt['base_library_sha256']
(O/'payload-receipt.json').write_text(json.dumps(dict(archives=payload,map_sha256=sha(mp),runtime_objects=json.loads((O/'objects.json').read_text()),corpus_response=json.loads((O/'verification.json').read_text())['corpus_sha256']),indent=2))
v=json.loads((O/'verification.json').read_text());v.update(check_nro='PASS',ISA='PASS; observations identical to96',symbol_audit='PASS',Vulkan_host=lav,review='single review pending',physical_test=False)
(O/'verification.json').write_text(json.dumps(v,indent=2))
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(ELF,N+'.elf'),(mp,N+'.map')]:shutil.copyfile(src,P/name)
for n in ['check_nro.log','isa.json','isa.log','objects.json','link-command.json','run-link.log','input-receipt.json','reference-receipt.json','payload-receipt.json','verification.json','symbol-audit.txt']:shutil.copyfile(O/n,P/n)
E=P/'producer-evidence';E.mkdir()
# Preserve existing test results and effective changed sources without rerunning duplicate tests.
for n in ['receipt.json','test.log','build.log','procedure.txt','verify.py']:shutil.copyfile(S/n,E/n)
shutil.copytree(S/'source',E/'source',copy_function=shutil.copyfile)
for n in ['qemu','lavapipe']:shutil.copytree(S/n,E/n,copy_function=shutil.copyfile)
shutil.copyfile(S/'procedure.txt',P/'procedure.txt')
shutil.copyfile(S.parent/'t1144/reused-qemu-summary.json',P/'reused-qemu-summary.json')
(P/'me1-dispatch-capture.cfg').write_bytes(b'd0b46c74 9472\n')
(P/'guia.txt').write_text("""T1172 (captura acotada del dispatch). 101-dispatch-capture-ME1.nro, desde integration/me1 f7b799af del productor /home/icasula/e1-spin-fastpath/src; referencia efectiva 96 y solo biblioteca 1c6d0e01, SHA256 09e7d778cf82cf3fe82f3cffd2275b90ffa051b5bb15aab967c2d20809638b20. Revision unica pendiente; sin FTP ni ejecucion fisica. Runtime, driver, tap, diario CPU y corpus exactos del 96; sin HLE del 100, C++ ni SLM nuevos. Referencia y payload: reference-receipt.json, payload-receipt.json y objects.json.
Opt-in antes del guest: copiar el fichero incluido me1-dispatch-capture.cfg a sdmc:/switch/me1-dispatch-capture.cfg. Bytes exactos hex: 643062343663373420393437320a; una linea d0b46c74 9472 seguida de LF. Seleccion congelada antes de precarga; cambiar exige reiniciar. Sin fichero valido conserva diagnostico del 96. Conservar opciones y activadores del 96, registrar combinacion aplicada y no modificar durante run. Ver procedure.txt para limites y recogida.
Recoger carpeta integra de sesion y dispatch-input-9472 junto al diario CPU completo. Exigir complete E inputs_durable, preparacion exitosa y misma identidad build/run, ordinal y tick. Ejecutar producer-evidence/verify.py sobre directorio y diario. complete solo acredita entradas persistidas antes del dispatch, no salida GPU ni solucion. No aceptar huerfanos o captura parcial; errores vetan envio. No interpretar memoria GPU posterior a DeviceLost como confirmacion de avance.
Concurrencia CPU: escritores guest y callbacks prioritarios siguen activos; no hay foto atomica multirrecurso ni ausencia de carreras acreditada. La captura cambia timing. Antes de afirmar equivalencia de reproduccion hay que comprobar esa concurrencia. No hay causa de DeviceLost demostrada ni entradas reales del incidente acreditadas.
Cobertura reutilizada: 20 casos QEMU de persistencia/fallos con Drain del 96 y escritores reales del 89 y lift_session; timeline, recursos e identidades son fixtures, sin Scheduler completo o Vulkan. Evidencia adicional 4dae8fac: lavapipe, Scheduler con cuerpo Switch y adaptador host, tres positivos y nueve negativos, preparacion GPU sintetica; sin Rasterizer/BufferCache completos, guest ni entradas del incidente. No hay validation layers; errores de wait/invalidate incluyen inyeccion. Revisar producer-evidence/lavapipe/receipt.json para limites exactos.
Horizon PENDIENTE: barrera, timeline e invalidate reales sobre arena importada y persistencia SD; lavapipe no acredita coherencia Horizon. Solo una prueba fisica posterior autorizada puede validarlo. Siete miembros cambiados de 186, 179 intactos. Enlace limpio, check_nro e ISA PASS; banco existente reutilizado sin duplicar pruebas. No afirma mejora de FPS ni cierre de DeviceLost.
""")
for n in ['t1172_compose.py','t1172_deliver.py','t1172_binary_evidence.py','e2_t39_probe.py']:shutil.copyfile(R/'scripts'/n,P/n)
def files():return {str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file() and f not in [P/'manifest.json',P/'SHA256SUMS']}
m=dict(task='T1172 (captura acotada del dispatch)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1172-nro101',integration_base='f7b799af0e1f13a36a7f052b207fb3b2cca58dfa',input='1c6d0e01',additional_host_evidence='4dae8fac',base='96-dispatch-journal-ME1',build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=files(),FTP=False,physical_test=False,verification=v)
(P/'manifest.json').write_text(json.dumps(m,indent=2))
subprocess.run(['python3',R/'scripts/t1172_binary_evidence.py',P,P/'binary-evidence'],check=True)
m['verification']['full_binary_binding']='PASS; binary-evidence/receipt.json';m['files']=files();(P/'manifest.json').write_text(json.dumps(m,indent=2));(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in m['files'].items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',m['build_id'],m['files'][N+'.nro'])
