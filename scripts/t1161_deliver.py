from pathlib import Path
import json,hashlib,subprocess,shutil,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1161';B=Path('/home/icasula/e2-t1149-slm-probe');S=Path('/mnt/v/masseffect/me1-sw2/out/t1159-diagnosis');P=Path('/mnt/v/masseffect/me1-sw2/out/t1161');N='98-slm-control-diagnostic-ME1';D=R/'runtime/switch'/('build-'+N);ELF=D/(N+'-nx2.elf');DK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads((B/'out/t1149-compose/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
nm=subprocess.check_output([DK+'nm',str(ELF)],text=True);dem=subprocess.check_output([DK+'nm','-C',str(ELF)],text=True)
assert 'lift_cpp_core' not in dem and 'T1122' not in dem
assert b'T1159 arm B disabled' in ELF.read_bytes()
rows=[l.split() for l in nm.splitlines()];wrappers=['__wrap_'+n for n in json.loads((O/'input-receipt.json').read_text())['link_wrap']]
for n in wrappers:assert sum(len(l)==3 and l[1] in ['T','t'] and l[2]==n for l in rows)==1,n
# Trace final machine-code routes, retaining complete selected function disassembly.
need=wrappers+['slm_t1149_before_ioctl2','slm_t1149_before_ioctl','slm_t1149_after_ioctl2','slm_t1149_after_ioctl','nvkmd_nvgpu_native_mem_create','nvk_device_ensure_slm','nvkmd_nvgpu_native_submit_once_endpoint']
need += [l[2] for l in rows if len(l)==3 and l[1] in ['T','t'] and any(x in l[2] for x in ['SlmTrial3Run','SlmTrial6Freeze','SlmHooks12BeforeSubmit','SlmHooks4Stop','SlmHooks4Good','SlmHooks7Install','SlmHooks5Start','CreateDeviceEv'])]
asm={n:subprocess.check_output([DK+'objdump','-d','--disassemble='+n,str(ELF)],text=True) for n in need}
for n in ['__wrap_nvIoctl','__wrap_nvIoctl2']:
 assert 'slm_t1149_before_ioctl' in asm[n] and 'slm_t1149_after_ioctl' in asm[n]
assert 'SlmHooks' in asm['slm_t1149_before_ioctl2']
assert 'SlmHooks' in asm['__wrap_nvIoctl3']
assert '__wrap_nvIoctl2' in asm['nvkmd_nvgpu_native_submit_once_endpoint']
assert '__wrap_calloc' in asm['nvkmd_nvgpu_native_mem_create'] and '__wrap_free' in asm['nvkmd_nvgpu_native_mem_create']
(O/'symbol-audit.txt').write_text('Exactly one definition per required wrapper\n'+'\n'.join(l for l in dem.splitlines() if any(n in l for n in wrappers) or 'slm_t1149' in l or 'SlmTrial::' in l or 'SlmHooks::' in l))
(O/'link-routes.txt').write_text('\n'.join(asm.values()))
v=json.loads((O/'verification.json').read_text());v.update(check_nro='PASS',ISA='PASS; inherited observations identical to97',wrapper_definitions={n:1 for n in wrappers},link_routes='link-routes.txt',native_physical=False,FTP=False,free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(ELF,N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,P/name)
for n in ['check_nro.log','isa.json','isa.log','objects.json','link-command.json','run-link.log','input-receipt.json','verification.json','symbol-audit.txt','link-routes.txt']:shutil.copyfile(O/n,P/n)
E=P/'producer-evidence';E.mkdir()
for n in ['sources','pinned-driver-source']:shutil.copytree(S/n,E/n,copy_function=shutil.copyfile)
for n in ['manifest.json','regression.json','regression-commands.json','host-tests.json','host-suite2.log','E2-procedure.txt','build3.log']:shutil.copyfile(S/n,E/n)
shutil.copyfile(S/'E2-procedure.txt',P/'E3-procedure.txt')
shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1149-compose/reused-qemu-summary.json'),P/'reused-qemu-summary.json')
(P/'guia.txt').write_text('T1161 (diagnostico del control SLM). 98-slm-control-diagnostic-ME1.nro: base binaria exacta 97 mas 41bae74f; desde integration/me1 en rama aislada. Sin C++; driver y tap identicos; 61 objetos runtime y corpus conservados. Entrega para revision unica, sin FTP ni prueba fisica propia.\nUna sola ejecucion A tras revision. Cerrar completamente antes de preparar. Conservar opciones, resolucion, instrumentacion, activadores y caches iniciales del 97, registrar archivos y hashes. Escribir exactamente A o A seguido de LF en sdmc:/switch/me1-slm-arm.txt; CRLF no valido. No ejecutar B: se rechaza en Freeze antes de crear dispositivo. No hay ruta guest: siempre sale. Mantener limite de 33554432 bytes y veto persistente. No reintentos ni aumento de limite o admision de memoria desconocida.\nLa finalidad es recoger direccion, tamano y fase del primer rango no resuelto. Evento kind=10: a=VA, b=bytes solicitados, c=scope (1 GPFIFO push, 2 QMD, 3 programa nativo), result=-30. Registra y devuelve null con fallo adhesivo: no lee ese rango ni lo admite por defecto. Kind=9: a=inicio GPU conocido, b=tamano, c=inicio CPU; kind=11: a=fd, b=numero de entradas, c=ioctl, solo intento. Kind=5 es admision del parser; kind=8 retorno real de ioctl, ninguno acredita finalizacion GPU.\nResultado probable: ABORT con error=30 y kind=10 persistido, VA registrada, tamano solicitado y scope en {1,2,3}; seleccionar el primer kind=10 por seq de esa sesion. No exigir una VA fija de las fixtures host. Puede abortar por otro fallo: conservarlo completo, sin inventar el rango ausente. El -4 de submit puede ser consecuencia del veto sintetico 0xf601; no acredita envio a Horizon, fallo GPU ni causa del DeviceLost del juego. No esperar arranque del guest, 600 segundos ni mejora SLM de esta sonda.\nRecoger carpeta INTEGRA sdmc:/me1/runs/<build>/<run>/ nueva: me1-slm.log, ambos .nak, me1-slm-native.bin incluso vacio, session, .partial, t8-fatal.log y emergency.log juntos, t272-stages.log, t8-buffer.log, t8-oom.log, t8-telemetry.log y t8-upstream.log, overlay/runtime y diagnosticos adicionales que existan. Adjuntar arm file exacto, overlay.cfg, activadores, opciones y caches iniciales/hashes. No mezclar sesiones. Tras rechazo solo se persisten copias CPU. No inspeccionar memoria GPU tras fallo. Ante llamada que no retorna preservar ultimo limite durable; el timeout de cinco segundos solo aplica si Vulkan devuelve.\nSi termina por exito excepcional, conservar igualmente native stats, NAK, programa, respaldo y QMD, correct_output, final wait code=0, complete error=0 y PROBE_ONLY guest_started=0. Ausencia o parcialidad no acreditan exito. El objetivo es diagnostico A; B permanece prohibido. Consultar E3-procedure.txt.\nLimites conocidos: slices directos del compositor no estan cubiertos por md->mems; programas en arenas GPU-cached/no host-mappable siguen sin soporte. Ledger CPU mas reservas GPU no demuestra cobertura completa de reservas directas; los 4 MiB fijos se conservan y un pico bajo no demuestra suficiencia. No fallback a arena completa, no nuevas lecturas/mapeos ni cambios de sincronizacion o ciclo de vida.\nReutilizados regresion del compositor/arena/semaforo originales con tap real (head/tail, ASan/UBSan, cero envios reales, veto adhesivo), 26 casos acreditados, cinco ensayos host y banco CPU/HLE heredado. Enlace limpio, check_nro e ISA PASS; comparacion integral ELF/NRO por conversor exacto incluida. No son prueba de aceptacion nativa ni dictamen nuevo.\n')
def file_manifest():return {str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file() and f not in [P/'manifest.json',P/'SHA256SUMS']}
# Initial manifest allows the read-only converter comparator to bind the sealed delivered inputs.
m=dict(task='T1161 (diagnostico del control SLM)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1161-slm-control',input='41bae74f',base='3f4c6372',integration_base='f7b799af',build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=file_manifest(),FTP=False,physical_test=False,verification=v)
(P/'manifest.json').write_text(json.dumps(m,indent=2))
subprocess.run(['python3',R/'scripts/t1161_binary_evidence.py',P,P/'binary-evidence'],check=True)
for n in ['t1161_compose.py','t1161_deliver.py','t1161_binary_evidence.py','e2_t39_probe.py']:shutil.copyfile(R/'scripts'/n,P/n)
m['files']=file_manifest();m['verification']['full_elf_nro_conversion']='PASS; binary-evidence/receipt.json';(P/'manifest.json').write_text(json.dumps(m,indent=2))
(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in m['files'].items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',m['build_id'],m['files'][N+'.nro'])
