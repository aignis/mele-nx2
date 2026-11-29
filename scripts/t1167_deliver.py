from pathlib import Path
import json,hashlib,subprocess,shutil,re
R=Path(__file__).resolve().parents[1];O=R/'out/t1167-compose';B=Path('/home/icasula/e2-t1161-slm-control');S=Path('/mnt/v/masseffect/me1-sw2/out/t1167');P=Path('/mnt/v/masseffect/me1-sw2/out/t1167-compose');N='99-slm-control-ME1';D=R/'runtime/switch'/('build-'+N);ELF=D/(N+'-nx2.elf');DK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=json.loads((O/'isa.json').read_text());b=json.loads((B/'out/t1161/isa.json').read_text());obs=lambda x:[(fn,line.split(':',1)[1].strip()) for fn,line in x['observed_sme_sve']]
assert not a['prohibited'] and obs(a)==obs(b)
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
nm=subprocess.check_output([DK+'nm',str(ELF)],text=True);dem=subprocess.check_output([DK+'nm','-C',str(ELF)],text=True)
assert 'lift_cpp_core' not in dem and 'T1122' not in dem
assert b'T1159 arm B disabled' in ELF.read_bytes()
rows=[l.split() for l in nm.splitlines()];wrappers=['__wrap_'+n for n in json.loads((O/'input-receipt.json').read_text())['link_wrap']]
for n in wrappers:assert sum(len(l)==3 and l[1] in ['T','t'] and l[2]==n for l in rows)==1,n
# Trace final machine-code routes, retaining complete selected function disassembly.
need=wrappers+['slm_t1166_malloc','nvkmd_nvgpu_native_arena_alloc_reclaimable','nvkmd_nvgpu_native_owner_finish_flush','nvkmd_nvgpu_native_batch_prepare_sources']+['slm_t1149_before_ioctl2','slm_t1149_before_ioctl','slm_t1149_after_ioctl2','slm_t1149_after_ioctl','nvkmd_nvgpu_native_mem_create','nvk_device_ensure_slm','nvkmd_nvgpu_native_submit_once_endpoint']
need += [l[2] for l in rows if len(l)==3 and l[1] in ['T','t'] and any(x in l[2] for x in ['SlmTrial3Run','SlmTrial6Freeze','SlmHooks12BeforeSubmit','SlmHooks4Stop','SlmHooks4Good','SlmHooks7Install','SlmHooks5Start','CreateDeviceEv'])]
asm={n:subprocess.check_output([DK+'objdump','-d','--disassemble='+n,str(ELF)],text=True) for n in need}
for n in ['__wrap_nvIoctl','__wrap_nvIoctl2']:
 assert 'slm_t1149_before_ioctl' in asm[n] and 'slm_t1149_after_ioctl' in asm[n]
assert 'SlmHooks' in asm['slm_t1149_before_ioctl2']
assert 'SlmHooks' in asm['__wrap_nvIoctl3']
assert '__wrap_nvIoctl2' in asm['nvkmd_nvgpu_native_submit_once_endpoint']
assert '__wrap_calloc' in asm['nvkmd_nvgpu_native_mem_create'] and '__wrap_free' in asm['nvkmd_nvgpu_native_mem_create']
assert '__wrap_malloc' in asm['nvkmd_nvgpu_native_arena_alloc_reclaimable']
assert 'slm_t1166_malloc' in asm['__wrap_malloc'] and 'mov\tx1, sp' in asm['__wrap_malloc'] and 'mov\tx2, x30' in asm['__wrap_malloc']
assert asm['nvkmd_nvgpu_native_arena_alloc_reclaimable'].count('<__wrap_malloc>')==3
(O/'symbol-audit.txt').write_text('Exactly one definition per required wrapper\n'+'\n'.join(l for l in dem.splitlines() if any(n in l for n in wrappers) or 'slm_t1149' in l or 'SlmTrial::' in l or 'SlmHooks::' in l))
(O/'link-routes.txt').write_text('\n'.join(asm.values()))
v=json.loads((O/'verification.json').read_text());v.update(check_nro='PASS',ISA='PASS; inherited observations identical to98',wrapper_definitions={n:1 for n in wrappers},link_routes='link-routes.txt',native_physical=False,FTP=False,free_C_GiB=shutil.disk_usage('/mnt/c').free/2**30)
(O/'verification.json').write_text(json.dumps(v,indent=2))
P.mkdir(exist_ok=False)
for src,name in [(R/'dist'/(N+'.nro'),N+'.nro'),(R/'dist'/(N+'.build.json'),N+'.build.json'),(ELF,N+'.elf'),(next(D.glob('*.map')),N+'.map')]:shutil.copyfile(src,P/name)
for n in ['check_nro.log','isa.json','isa.log','objects.json','link-command.json','run-link.log','input-receipt.json','verification.json','symbol-audit.txt','link-routes.txt']:shutil.copyfile(O/n,P/n)
E=P/'producer-evidence';E.mkdir()
for task in ['t1166','t1167']:
 shutil.copytree(S.parent/task,E/task,copy_function=shutil.copyfile,ignore=shutil.ignore_patterns('libshadps4_videocore_sw2.a','probe-linkcheck.o'))
shutil.copyfile(S/'E2-procedure.txt',P/'E3-procedure.txt')
shutil.copyfile(Path('/mnt/v/masseffect/me1-sw2/out/t1149-compose/reused-qemu-summary.json'),P/'reused-qemu-summary.json')
(P/'guia.txt').write_text("""T1167 (control SLM con arena). 99-slm-control-ME1.nro, base exacta 98 mas 06ef47b05 y bc620ea17, compuesto desde integration/me1 f7b799af del productor /home/icasula/e1-spin-fastpath/src en rama aislada e2/t1167-nro99. Sin FTP. Revision unica del candidato completo antes de cualquier ejecucion fisica.
Una sola ejecucion A. Cerrar completamente la aplicacion antes de preparar. Conservar opciones, resolucion, instrumentacion, activadores y politica de caches del 98; registrar archivos y hashes iniciales. Escribir exactamente A o A seguido de LF en sdmc:/switch/me1-slm-arm.txt; CRLF no valido. B sigue rechazado antes de crear dispositivo. La sonda siempre termina antes del guest. No reintentar tras veto, no ampliar 33554432 bytes ni admitir memoria desconocida.
Objetivo fisico: acreditar admision de la reserva directa, IPC real y confirmacion CPU de fence antes de cualquier perdida del dispositivo. Exigir final wait code=0, complete error=0, correct_output y PROBE_ONLY guest_started=0; conservar NAK, programa nativo, QMD, respaldo y estadisticas completos. Intento/evento 11, admision/evento 5 y retorno ioctl/evento 8 no acreditan por si solos finalizacion GPU. No usar memoria GPU leida tras DeviceLost como prueba de avance.
Eventos CPU: 12 indice GPFIFO/VA/longitud; 13 arena/serial/cargo previo; 14 registro/serial/cargo admitido; 15 retirada y credito (cero para registros anteriores no cobrados); 16 rango aceptado/bytes/serial; 10 primer fallo de resolucion VA/bytes/fase. Fases 1 GPFIFO, 2 QMD, 3 programa. Primer veto persistente termina experimento; conservar cualquier fallo completo sin reposicion selectiva ni asumir direcciones de fixtures.
Recoger INTEGRA la nueva carpeta lift_session sdmc:/me1/runs/<build>/<run>/, sin mezclar sesiones ni sobrescribir evidencia 98: me1-slm.log, ambos .nak, me1-slm-native.bin incluso vacio, session, .partial, t8-fatal.log junto con emergency.log, t272-stages.log, t8-buffer.log, t8-oom.log, t8-telemetry.log, t8-upstream.log y cualquier overlay/runtime/diagnostico adicional. Adjuntar arm file exacto, overlay.cfg, activadores, opciones y caches iniciales/hashes. Ante llamada que no retorna, preservar ultimo limite durable; timeout de cinco segundos solo aplica si Vulkan devuelve.
Cobertura reutilizada y sellada en producer-evidence: QEMU ejecuta compositor, arena, submit y tap reales con observadores activos; owner/TLS, IPC, comandos, QMD y programa son fixtures CPU. Un envio callback y error cero acreditan recorrido instrumentado, no IPC Horizon ni shader NVIDIA. Lavapipe ejecuta A con SPIR-V de produccion identico, fence, invalidate y 32 resultados correctos, pero no usa arena/tap OunceVK ni acredita SLM nativo. Horizon PENDIENTE: IPC, ejecucion nativa, fence y salida correctos requieren esta unica A fisica. No habilitar B ni afirmar solucion del DeviceLost del juego.
Limite 32 MiB, cargo fijo 4 MiB, veto y politica de memoria/sincronizacion intactos. Sin fallback de arena completa; memoria GPU-cached/no host-mappable continua vetada. Ver E3-procedure.txt y producer-evidence/t1167/gate-receipt.json.
""")
def file_manifest():return {str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file() and f not in [P/'manifest.json',P/'SHA256SUMS']}
# Initial manifest allows the read-only converter comparator to bind the sealed delivered inputs.
m=dict(task='T1167 (control SLM con arena)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e2/t1167-nro99',input=['06ef47b05','bc620ea17'],base='8ce74e7c',integration_base='f7b799af',build_id=json.loads((P/(N+'.build.json')).read_text())['build_id'],files=file_manifest(),FTP=False,physical_test=False,verification=v)
(P/'manifest.json').write_text(json.dumps(m,indent=2))
subprocess.run(['python3',R/'scripts/t1167_binary_evidence.py',P,P/'binary-evidence'],check=True)
for n in ['t1167_compose.py','t1167_deliver.py','t1167_binary_evidence.py','e2_t39_probe.py']:shutil.copyfile(R/'scripts'/n,P/n)
m['files']=file_manifest();m['verification']['full_elf_nro_conversion']='PASS; binary-evidence/receipt.json';(P/'manifest.json').write_text(json.dumps(m,indent=2))
(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in m['files'].items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True)
print('DELIVERY PASS',m['build_id'],m['files'][N+'.nro'])
