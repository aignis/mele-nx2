from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1135';B=Path('/home/icasula/e2-t1129-devicelost');S=Path('/home/icasula/e3-t1132');P=Path('/mnt/v/masseffect/me1-sw2/out/t1135');N='94-dispatch-isolate-ME1';D=R/'runtime/switch'/('build-'+N)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads((B/'out/t1129/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-C',str(D/(N+'-nx2.elf'))],text=True)
assert 'lift_cpp_core' not in nm and 'T1122' not in nm
for name in ['lift_session_fatal_write','T1125::progress']:assert name in nm,name
allowed=['renderer/switch_videocore/diagnostics/t1132_persist.h']
changed=subprocess.check_output(['git','diff','c0839d99','HEAD','--name-only','--','runtime','renderer'],cwd=R,text=True).splitlines();assert changed==allowed,changed
# Verify the tests reused by the mandatory E3 library builder are exactly its input sources.
for n in ['tests/t1132/build.py','tests/t1132/test.py','tests/t1132/writer.c','tests/t1132/persist.cpp','tests/t1132/procedure.txt']:
 assert (R/n).read_bytes()==(S/n).read_bytes(),n
v=json.loads((O/'verification.json').read_text());v.update(check_nro='PASS',ISA='PASS; inherited observations identical to93',cpp_symbols_absent=True,production_source_changes=changed,free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,P/name)
for name in ['check_nro.log','isa.json','isa.log','objects.json','link-command.json','run-link.log','input-receipt.json','verification.json']:shutil.copyfile(O/name,P/name)
shutil.copyfile(S/'tests/t1132/procedure.txt',P/'E3-procedure.txt')
E=P/'E3-tests';E.mkdir()
for n in ['build.py','test.py','writer.c','persist.cpp']:shutil.copyfile(S/'tests/t1132'/n,E/n)
shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1129/reused-qemu-summary.json'),P/'reused-qemu-summary.json')
shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1129/guia.txt'),P/'inherited93-procedure.txt')
(P/'guia.txt').write_text("""T1135 (persistencia del diagnostico). Candidato 94-dispatch-isolate-ME1.nro. Desde integration/me1, payload aislado c0839d99 mas 5540155b; runtime y corpus exactos del 93, sin C++ ni overlay posterior. El 93 de out/t1129 sigue intacto y bloqueado. Candidato para comprobar el cierre del bloqueo de persistencia en la revision existente. Sin FTP; prueba fisica pendiente.
Conservar datos, save, overlay.cfg y opciones del 93: instrumentacion, muestreo, resolucion, global wait, EOP y textura. Guardar opciones/activadores de cada run. Cerrar por completo antes de cambiar activadores y arrancar; no cambiarlos durante el proceso.
A: control desarmado, ausentes sdmc:/switch/me1-breadcrumbs.enable y sdmc:/switch/me1-dispatch-isolate.enable. B: presente solo me1-breadcrumbs.enable. C: presentes AMBOS archivos vacios en sdmc:/switch/. Aislamiento exige breadcrumbs armado y solo afecta dispatch directo cs=d0b46c74; conserva los dos Scheduler::Finish del 93. Buscar T1076_ATTACH ok y T1125_ISOLATION enabled=1 en C. Si no alcanza el target, no se acredita ejercicio del aislamiento. Las sincronizaciones modifican los tiempos y no son una mejora de rendimiento.
Recorrido fisico pendiente: permanecer 600 segundos en primera escena con telemetria guardada y continuar hasta la SEGUNDA carga de nave GLO_Relay_LOAD, igual que el 93. Comparar B y C con mismas opciones y recorrido; conservar control A. No hay cierre automatico a 600 segundos. Cerrar normalmente y esperar escrituras; ante cuelgue preservar todo antes de otro arranque.
Recoger carpeta INTEGRA sdmc:/me1/runs/<build>/<run>/, incluidos t8-fatal.log Y emergency.log, session, .partial, overlay.log, runtime-lift.log y telemetria. No seleccionar un unico registro ni mezclar runs. Guardar tambien identidad del NRO y configuracion aplicada.
Antes de cada espera aislada, T1132_BEFORE_FINISH registra ordinal y phase=drain_previous o drain_target mediante escritor sincrono. Si la espera no retorna y no hay fatal callback, solo se garantiza ese registro cuando al menos un descriptor lo acepta y sincroniza. No implica volcado posterior ni identifica al culpable; si ambos descriptores fallan no se garantiza persistencia.
Hasta 65536 bytes se conserva el formato previo. Para un volcado mayor, seguir E3-procedure.txt: T1132_CHUNK lleva offset, bytes, total y fnv1a32. Usar solo payload completo de la longitud anunciada y hash valido; combinar ambos registros, deduplicar por offset y exigir cobertura contigua hasta total. Un prefijo parcial o copia no sincronizada del principal puede requerir respaldo. Cobertura incompleta no representa la ventana completa.
Enlace limpio, check_nro e ISA PASS. Dos miembros modificados de 186 respecto al 93, otros 184 intactos. Pruebas especificas de E3 reutilizadas sin repetir: escritor real, 128 filas, fragmentacion, principal/respaldo, fallo parcial y fsync, cuatro esperas interrumpidas, ASAN/UBSAN; tests obligatorios antes de generar su biblioteca final. QEMU heredado del 90 solo controla CPU/HLE con VC mock; no ejecuta este NRO ni valida Horizon/GPU o diez minutos fisicos. No se afirma cierre fisico del bloqueo.
""")
files={str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file()}
m=dict(task='T1135 (persistencia del diagnostico)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1135-persist',input='5540155b',base='c0839d99',build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=files,FTP=False,physical_test=False,review='existing review pending persistence closure',verification=v)
(P/'manifest.json').write_text(json.dumps(m,indent=2));(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',m['build_id'],files[N+'.nro'])
