from pathlib import Path
import json,hashlib,subprocess,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1127';B=Path('/home/icasula/e2-t1100-overlay');P=Path('/mnt/v/masseffect/me1-sw2/out/t1122/79246b6a');N='92-cpp-core-ME1';D=R/'runtime/switch'/('build-'+N);OUT=Path('/mnt/v/masseffect/me1-sw2/out/t1127')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads((B/'out/t1100/isa.json').read_text())
obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
assert 'PASS' in (O/'check_nro.log').read_text()
corpus=json.loads((O/'corpus-verification.json').read_text());assert len(corpus['unchanged'])==465
obj=json.loads((O/'objects.json').read_text());assert [n for n in obj['base91'] if obj['base91'][n]!=obj['candidate'][n]]==['runtime_lift.o']
lib=B/'out/t1100/libshadps4_videocore_sw2.a'
# Production GPU, resolution, overlay and session sources must remain identical to 91.
paths=['renderer','runtime/bare','runtime/switch/source']
changed=subprocess.check_output(['git','diff','12e678ae','HEAD','--name-only','--',*paths],cwd=R,text=True).splitlines()
assert set(changed)=={'runtime/switch/source/'+n for n in ['runtime_lift.c','lift_cpp_core.cpp','lift_cpp_core_adapter.S','lift_cpp_core_model.h','lift_cpp_core_select.c','lift_cpp_core_select.h']},changed
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(D/(N+'-nx2.elf'))],text=True)
for name in ['lift_cpp_core_605120','lift_cpp_core_guest_entry','lift_cpp_core_boot','lift_cpp_core_enabled']:assert name in nm,name
verification=dict(task='T1127 (NRO C++ experimental)',base91='12e678ae',input_commit='79246b6a',gpu_library_sha256=sha(lib),corpus_objects=466,replaced_once='code_125.o',unchanged=465,runtime_changed=['runtime_lift.o'],unchanged_runtime_objects=len(obj['candidate'])-1,production_source_changes=changed,DeviceLost_changes=False,check_nro='PASS',isa='PASS; inherited observations identical to 91',reused_tests=json.loads((P/'receipt.json').read_text())['tests'],physical_test='PENDING',performance='PENDING selector overhead vs exact91 and C++ vs ARM64; no global/FPS claim',free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(verification,indent=2))
OUT.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(D/(N+'-nx2.elf'),N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,OUT/name)
for name in ['check_nro.log','isa.json','isa.log','objects.json','corpus-verification.json','link-command.json','run-link.log','runtime-build.log','verification.json','switch-corpus.rsp','switch-corpus.receipt.json']:shutil.copyfile(O/name,OUT/name)
shutil.copyfile(P/'receipt.json',OUT/'E1-receipt.json')
for name in ['test.json','qemu-validation.json','thor-validation.json']:shutil.copyfile(P/'tests'/name,OUT/('E1-'+name))
# Include exact 91 control for review and later physical overhead measurement.
C=OUT/'control91';C.mkdir()
for name in ['91-overlay-ME1.nro','91-overlay-ME1.build.json','delivery.json']:shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1100')/name,C/name)
(OUT/'guia.txt').write_text("""T1127 (NRO C++ experimental), candidato 92-cpp-core-ME1.nro. Compuesto desde integration/me1 con 79246b6a, GPU/resolucion/overlay exactos del 91. Sin cambios DeviceLost. Revision unica del candidato completo pendiente; no FTP.
Selector antes de arrancar: sdmc:/me1/cpu-core.txt con exactamente arm64 o cpp (ASCII, LF opcional; no BOM ni CRLF). Ausente/invalido usa ARM64. Crear/configurar fuera del juego; se congela antes de crear threads guest. Cambiar el archivo exige cerrar completamente y reiniciar el NRO. Independiente de instrumentacion y muestreo. Guardar archivo exacto con cada captura. Buscar CPU_CORE T1122 applied=arm64|cpp frozen=1 restart_required=1 en runtime-lift.log del run.
Datos: mismos guest_image.bin, ME1, save, overlay.cfg y ajustes del 91 existente. No requiere corpus de la sonda en SD. No importar caches con identidad89/91 como si fueran del 92. Identidad92 nueva: conservar el mismo estado de calentamiento por destino y excluir preparacion de shaders de ventanas cronometradas.
Puerta fisica pendiente: arrancar cada ruta, alcanzar la misma primera escena y mantener 600 segundos sin cuelgue con telemetria guardada. Los 600 segundos se cuentan en escena, excluyendo carga. Cerrar normalmente y esperar fin de escritura; recoger carpeta completa sdmc:/me1/runs/<build-id>-<run-id>/ (incluidos .partial, session, runtime-lift.log, telemetria y errores). Ante cuelgue preservar todo sin volver a arrancar antes de recogerlo. No hay temporizador automatico de cierre.
Sobrecoste del selector: comparar control91/91-overlay-ME1.nro exacto frente a 92 con arm64 explicito. Mantener save, escena, recorrido, duracion, GPU, modo energia, resolucion configurada, instrumentacion, muestreo y calentamiento identicos. Alternar AB/BA y repetir; guardar identidad y run de ambos. Esta diferencia incluye gate, selector y disposicion binaria, no es mejora C++. Despues comparar 92 arm64 contra el mismo 92 cpp, con reinicio entre rutas y las mismas condiciones. Informar tiempos/FPS y dispersion con trabajo comparable, errores y cuelgues; no afirmar ganancia global a partir de micropruebas. La etiqueta720p no acredita resolucion efectiva ni todos los pases.
QEMU y Thor de E1 reutilizados por identidad de objetos, sin repetirlos: 32 estados, 4096 mutaciones, 186/186 cobertura y gate OFF/ON. No prueban el juego Horizon ni GPU ni 10 minutos fisicos. check_nro e ISA pasan; falta revision y prueba fisica.
""")
files={str(f.relative_to(OUT)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in OUT.rglob('*') if f.is_file()}
build=json.loads((OUT/(N+'.build.json')).read_text())
(OUT/'manifest.json').write_text(json.dumps(dict(task='T1127 (NRO C++ experimental)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),build_id=build['build_id'],files=files,FTP=False,physical_test=False),indent=2))
(OUT/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()))
subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=OUT,check=True)
print('DELIVERY PASS',build['build_id'],files[N+'.nro'],verification['free_C_GiB'])
