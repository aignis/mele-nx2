from pathlib import Path
import subprocess,hashlib,json,struct
R=Path('/mnt/v/masseffect/wt-e1-native-compose');P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/profile-lifecycle-fix';O.mkdir(exist_ok=True)
BASE='901b9fcc7ee9bcccbe0ca246b3af8d6c6eef2751'
def sha(b):return hashlib.sha256(b).hexdigest()
elf=P/'out/128b-on133-driver-profile-prepared/128b-driver-profile-on133-ME1-nx2.elf';assert sha(elf.read_bytes())=='dfeebb2f8bbf3a84e9e6761b2c46977a90fe43d5adf0f0bf10802e1c5f8e1e70'
checks={};sources={}
for f in ['runtime/switch/source/lift_session.c','runtime/bare/guest_context.c','runtime/switch/profiler/profiler.c','runtime/switch/profiler/switch_capture.c','renderer/switch_videocore/diagnostics/t351_host_import.h']:
 b=subprocess.check_output(['git','--git-dir='+str(P/'.git'),'show',BASE+':'+f]);actual=(R/f).read_bytes();assert actual.replace(b'\r\n',b'\n')==b;sources[f]={'base_commit':BASE,'blob_sha256':sha(b),'working_sha256':sha(actual),'byte_match':actual==b,'content_match_after_crlf_normalization':True}
for name,start,end in [('context',0xa490e00,0xa490ec8),('sink',0xa4d4220,0xa4d4290),('bind',0xa48e0e4,0xa48e3c0),('host_import',0xa7566c0,0xa756ae0),('tls',0xac97a58,0xac97a64)]:
 text=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',f'--start-address={start}',f'--stop-address={end}',str(elf)],text=True);(O/(name+'.dis')).write_text(text)
 if name=='host_import':assert '<lift_session_fatal_write>' in text;checks['T351_report_calls_fatal_sink']=True
 if name=='sink':assert '<pf_switch_failure>' in text;checks['sink_unconditionally_notifies_failure_before_payload_check']=text.index('<pf_switch_failure>')<text.index('cmp\tx20')
 if name=='context':assert '<pf_activate>' in text;checks['effective_context_has_activation_hook']=True
checks['published_session_missing_effective_hook']='pf_switch_failure' not in (R/'runtime/switch/source/lift_session.c').read_text()
checks['published_context_missing_effective_hook']='pf_activate' not in (R/'runtime/bare/guest_context.c').read_text()
run=next((P/'out/physical-results-20261201/profile').rglob('t8-fatal.log')).parent
fatal=(run/'t8-fatal.log').read_text();assert 'T351_HOST_IMPORT success=1 step=complete VkResult=0' in fatal;checks['persisted_success_report']=True
partial=(run/'guest-functions.partial').read_bytes();m=struct.unpack('<20Q',partial[160:320]);checks['terminal_metadata']={'owner':m[8],'actual_start_ns':m[10],'end_ns':m[11],'ticks':m[12],'state':m[16],'reason':m[17]};assert m[8]==m[10]==m[12]==0 and m[16:18]==(4,1)
em=(run/'emergency.log').read_text();conf=[l for l in em.splitlines() if 'profiler.bind.conflict' in l];assert len(conf)==1;checks['bind_conflict']=conf[0];checks['conflict_owner_write_provenance']='NOT_ESTABLISHED'
(O/'source-hashes.json').write_text(json.dumps(sources,indent=2));(O/'checks.json').write_text(json.dumps(checks,indent=2))
(O/'design.txt').write_text("""T1652 (ciclo de vida). Base 901b9fcc, candidato ELF dfeebb2f, NRO 06ae08c4. No compilacion, NRO ni FTP.
Demostrado: T351 report(success=1) persiste via lift_session_fatal_write en el ELF; el sink llama pf_switch_failure antes de validar payload. Log fatal contiene RUN_BEGIN y T351 success=1; cierre PARTIAL/FATAL owner=0, ticks=0 precede a las marcas. El reporte informativo es un emisor efectivo de FATAL. No se acredita que sea el primer/solo emisor cronologico: no hay timestamp del primer CAS ni registro del llamador.
Bloqueo de identidad: fuentes 901b9fcc lift_session.c y guest_context.c carecen de hooks presentes en el ELF. hashes exactos publicados en source-hashes.json. No cambiar esas fuentes incompletas como si fueran las efectivas.
Bind independiente: log key=13931ad0 requested_owner=3834b7de38 existing_owner=1683af68 conflict=3. pf_activate rechaza active bajo locks; contexto efectivo llama pf_activate antes de publicar pointer. __aarch64_read_tp solo escribe x0; no acredita corrupcion de x1 por ese helper. No hay traza del bind que escribio existing_owner ni de su retiro: imposible distinguir propietario real vivo, ausencia de retiro, argumento/ABI anterior o colision de identidad. No se acredita causa raiz del propietario discrepante. No robar bind, no sustituir owner por token constante, no eliminar conflicto.
Diseno para revision, no parche: recuperar primero las fuentes efectivas de session/context con hashes contra objetos. Separar API de persistencia informativa (mismo raw_record/fallback/flush) de notificacion fatal; T351 success usa persistencia sin aborto; rutas de error autenticas conservan notificacion. No filtrar por texto dentro del sink ni silenciar failure/buffer_failure. Registrar primer CAS fatal con emisor/tiempo en memoria CPU; registrar bind/retire con key, token nativo y generacion en las transiciones ya sincronizadas. No introducir rearmado ni relajar locks. Especificar API solo tras resolver fuente efectiva y revision.
Comprobaciones exigidas al parche futuro: success T351 no cambia reason; fatal autentico antes/despues de ready aborta; error de escritura mantiene fallback y sincronizacion; identidad TLS por hilo y contexto por fibra, retiro explicito, conflictos genuinos preservados; ARMED previo a marca, RUN 45 s, COMPLETE y PF_DRIVER valido. Pruebas aqui son lectura dirigida de evidencia, no pruebas de un arreglo ni validacion fisica.
No se entrega delta.patch ejecutable: faltan fuentes efectivas y procedencia del primer owner. Patch especulativo expresamente evitado. Siguiente paso: recuperar fuente de ambos objetos heredados y acreditar caller/owner inicial; revisar correccion antes de nueva captura.
""")
(O/'patch-status.json').write_text(json.dumps({'status':'NO_PATCH_INSUFFICIENT_EVIDENCE','runtime_changed':False,'blockers':['Effective session/context sources do not match published base','Origin and retirement of existing bind owner not observed'],'next':'Review evidence; recover effective sources and owner lifecycle'},indent=2))
print('PASS directed evidence checks; NO runtime patch; source identity and bind provenance blockers explicit')
