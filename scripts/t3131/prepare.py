"""Prepare local next-session guide only; never performs FTP or changes Xbox transfer."""
from pathlib import Path
import json,hashlib,subprocess
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3131';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
old=json.loads((R/'out/t3073/session.json').read_text());entries=[]
for task,path in [('control','out/t2643/F4-V1-T2592-ME1.nro'),('T3103','out/t3103/T3103-mark-capture.nro'),('T3125','out/t3125/T3125-manual-ticket-cpu.nro'),('T3117','out/t3117/T3117-calibration-pawn.nro')]:
 p=R/path;entries.append(dict(task=task,nro=path,remote='/switch/'+p.name,sha256=sha(p),bytes=p.stat().st_size,on_sd='NOT_CHECKED_LOCAL_ONLY'))
assert entries[0]['sha256']==old['control']['sha256']
for e in entries[1:]:
 rec=json.loads((R/'out'/e['task'].lower()/'receipt.json').read_text());assert rec['artifacts'][Path(e['nro']).name]['sha256']==e['sha256']
checks={
 'control':dict(marker='HUD Marcar tramo starts telemetry comparison origin; no present-waits producer',trigger='normal startup with GFX_DIAG OFF',close='in-app + and - together; orderly session shutdown',collect=['t8-telemetry.log','all run logs']),
 'T3103':dict(marker='HUD -> lift_vc_present_mark + lift_profile_mark',trigger='mark drains prior in-flight presents, then starts capture',close='first SAMPLER >95s requests close; active presents drain; ordered application exit flushes',collect=['present-waits.jsonl','t8-telemetry.log','all run logs'],validation='closed footer; dropped=0; coherent IDs and #834 boundaries; 40000 post-mark cap; SAMPLER reserve 1MiB'),
 'T3125':dict(marker='HUD ack -> admission_request -> presentation poll -> explicit_admission_arm',trigger='scene marker presence defers automatic arm; manual mark starts r0seg_begin(manual=true)',close='third RV_FRAME cuts; subsequent CP boundary closes active interval, foreign-thread final stop retains open interval as partial; orderly exit serializes',collect=['r0v3-*.bin.segments.json','r0v3-*.bin.profile.json','r0v3-*.bin.cpu.json','all run logs and errors/partials'],analysis='python scripts/t3129/analyze.py RUN_DIRECTORY RESULT.json',validation='loss=false, complete flags and CPU reader rc; incomplete never zero; no CPU split for cross-frame intervals'),
 'T3117':dict(marker='lift_calibration_marker exchanges active to zero; only first active mark captures',trigger='valid calibration.enable + guest image + no autobench/diagnostic arms input collection before guest startup',close='mark snapshots Pawn and input history, emits pawn_search, fflush/fsync/fclose before persistent CAL result',collect=['calibration.jsonl','all run logs'],validation='first Pawn rejection and class/property metadata; preserve failure as evidence; no performance claim or asserted scene_ready')}
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector')];evidence=[]
for commit,paths in [('fc93b236',['runtime/switch/source/lift_overlay.c','runtime/switch/source/lift_session.c','renderer/base133/layers/01/backend.cpp']),('5edb6858',['runtime/switch/source/t2736/capture.cpp','runtime/switch/source/t2736/segments.inc']),('77a42e24',['runtime/switch/source/lift_calibration_switch.c'])]:
 for path in paths:
  b=subprocess.check_output(G+['show',commit+':'+path]);evidence.append(dict(commit=commit,path=path,sha256=hashlib.sha256(b).hexdigest()))
guide='''T3131 - PROXIMA TANDA; GUIA LOCAL, SIN PETICION DE SESION AHORA
Orden: control F4-V1+T2592 -> T3103 -> T3125 -> T3117.
Xbox sigue EN CURSO. Esta preparacion no toca FTP, STOP ni configuraciones remotas.

Acciones del usuario (E4 prepara cada etapa antes de abrirla):
1. CONTROL: desde menu inicial cargar el guardado acordado de Normandy. Mismo modo, alimentacion, ajustes y relojes efectivos en las cuatro etapas; no mover camara ni personaje. Abrir HUD con ZL+ZR+Minus 1 s, Opciones > Marcar tramo [A] UNA vez; cerrar HUD con B antes de 5 s. Esperar 100 s sin tocar. Cerrar ordenadamente con + y - juntos y esperar lanzador.
2. T3103: repetir mismo guardado y misma marca unica; cerrar HUD antes de 5 s y esperar 100 s inmovil. La marca inicia PRESENT; primera muestra posterior a 95 s solicita cierre. Cerrar con + y - juntos y esperar lanzador. Ventanas 35-55/55-75/75-95 s: ninguna pausa, carga o cambio de reloj; conservar errores, nunca repetir buscando resultado favorable.
3. T3125: cargar el mismo guardado. Esperar CP READY (no ACTIVO previo a la marca); marcar UNA vez en HUD y cerrar con B. La marca dispara la sonda en el siguiente present; captura tres eventos de cuadro, no 100 s. Esperar estado detenido/cerrado o error, conservarlo, cerrar con + y - juntos. No volver a marcar para reconocer/rearmar. Si no alcanza cierre, informar el estado y cerrar ordenadamente; la captura parcial sigue siendo evidencia.
4. T3117: mismo guardado/camara. Ver CAL armado; marcar UNA vez. Esta marca toma la instantanea, finaliza las entradas y cierra calibration.jsonl; no inicia una ventana de 100 s. Esperar resultado CAL persistente (tambien si es rechazo/error), anotarlo y cerrar con + y - juntos. Es calibracion, no una medicion de rendimiento.
5. Comunicar fin de tanda y cualquier error/pausa/entrada accidental; no cerrar por HOME ni apagar. No usar L3+R3: diagnostico OFF. Si un titulo falla, conservar logs y reportar, sin repetir automaticamente.

SOLO E4 - configuracion y recogida (no son acciones del usuario):
Antes de cada etapa inventariar presencia, bytes y SHA de originales; tools/sw2_ftp exclusivamente, nuevas rutas/recibos T3131 por etapa. No reutilizar restauraciones antiguas. No efectuar operaciones de consola desde esta receta local; coordinar futuro lote sin interrumpir ahora Xbox.
Control/T3103: calibration.enable, autobench.cfg, me1-r0v3.cfg, me1-r0v3.scene y me1-gpu-scale.cfg ausentes; diagnostico OFF.
T3125: /switch/me1-r0v3.cfg exactamente 3 LF (33 0a); /switch/me1-r0v3.scene PRESENTE antes de arrancar: su existencia bloquea el autoarmado y muestra READY. En modo 6 no se interpreta su contenido; usar payload manual LF y conservar/restaurar original. Calibration, autobench y GPU ausentes; diagnostico OFF. Sin scene la captura automatica NO es valida como captura manual de Normandy.
T3117: /me1/calibration.enable exactamente T2717 CALIBRATION ONLY LF; autobench, CP cfg/scene y GPU ausentes; diagnostico OFF. Verificar guest_image.bin esperado; la ausencia de calibracion o rechazo no se convierte en cero coste.
Entre etapas restaurar originales/ausencias byte a byte; conservar perfiles, relojes y ajustes. Tras ultima etapa restaurar tambien scene. Subida futura: SHA y SIZE de cada NRO; no afirmar presencia SD desde esta guia.
Recoger run exacto por build/run: control t8-telemetry.log; T3103 present-waits.jsonl y t8-telemetry.log; T3125 r0v3-*.bin.segments.json, .profile.json y .cpu.json; T3117 calibration.jsonl. Conservar SIEMPRE todos los logs, errores y parciales del run. Fallback CP: /switch/r0v3-* si lift_session_path falla; correlacionar epoch, no mezclar runs. No exigir .cpu-snapshots.json: no es salida de este productor.
Verificar tamanos/hashes descargados; solo runs terminados pasan RNFR/RNTO a /me1/runs-old/<build>/<run> mediante tools/sw2_ftp, nunca borrar. Archivo faltante es evidencia incompleta, no cero. Lector CP: python scripts/t3129/analyze.py DIRECTORIO_RUN RESULTADO.json.
Guia anterior T3073 reutilizada; se sustituyen candidatos antiguos y se retira su orden de pausar Xbox. T3030 y T2994 no forman parte de estas cuatro etapas; no ejecutar extras sin encargo.
'''
(O/'GUIA-T3131.txt').write_text(guide,encoding='utf-8');(O/'session.json').write_text(json.dumps(dict(task='T3131',status='LOCAL_PREPARATION_ONLY',supersedes='out/t3073/session.json for these four stages',previous_sha256=sha(R/'out/t3073/session.json'),entries=entries,producer_checks=checks,evidence=evidence,xbox='KEEP_RUNNING_NO_REMOTE_ACTION',guide_sha256=sha(O/'GUIA-T3131.txt')),indent=2));print('PASS four hashes; guide and producer checks prepared locally')
