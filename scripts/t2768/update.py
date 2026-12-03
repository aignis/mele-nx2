"""Correct the existing morning session using completed local receipts only."""
import hashlib,json
from pathlib import Path
P=Path('V:/masseffect/me1-sw2');S=P/'out/t2749/session.json'
j=json.loads(S.read_text());a=json.loads((P/'out/t2761/activation/receipt.json').read_text());u=json.loads((P/'out/t2758/live-receipt.json').read_text())
assert a['complete'] and a['remote_modified'] and a['mode']=='activate'
assert u['complete'] and len(u['files'])==2
names=['T2745-t2715.nro','T2745-t2731.nro'];markers=['/switch/me1-drv0.cfg','/switch/me1-gpu-timestamp.cfg']
for i,(name,marker) in enumerate(zip(names,markers)):
 f=u['files'][i];assert f['remote']=='/switch/'+name and f['published'] and f['integrity']['verified']
 assert f['sha256']==j['approved_probes'][i]['sha256']==f['integrity']['sha256']
 original=a['originals'][i];assert original['remote']==marker and original['installed'] and not original['exists']
 assert original['retired']==marker+'.saved-T2761-applied'
 assert (P/'out/t2761/activation'/('active-'+str(i))).read_bytes()==b'1\n'
assert a['originals'][2]['remote']=='/switch/me1-drv0-interactive.cfg' and not a['originals'][2]['exists'] and not a['originals'][2]['installed']
assert j['probe_activation']['originals']==a['originals']
restore=P/'out/t2761/restoration/receipt.json'
assert not restore.exists(), 'Restoration now has evidence; reassess before correcting pending state'
j.update(remote_config_modified=True,restoration_pending=True,physical_execution_status='NOT_VERIFIED_NO_PHYSICAL_RESULT_CLAIM',followup_task='T2768')
j['probe_activation'].update(restoration_status='PENDING_AFTER_COMPLETED_PROBE_RUNS',activation_verified=True,physical_result=None,
 restore_expected_absent=markers+['/switch/me1-drv0-interactive.cfg'])
j['guide']=[
 'Manana: basta lanzar T2745-t2715.nro (DRV0), cerrar, y despues T2745-t2731.nro (GPU timestamps). Ambos marcadores hex310a ya quedaron instalados y verificados en T2761; no editar archivos ni cambiar relojes/overlay.',
 'Ambas sondas son automaticas: la pantalla aparece muy brevemente y salen sin botones; watchdog50s. La observacion visual NO acredita exito, fallo ni resultado fisico: E4 recogera veredicto y errores de los logs SD despues del cierre.',
 'DRV0: journal /switch/drv0-start-*.log y resultados /switch/drv0/. Timestamps: journal /switch/gpu-timestamp-start-*.log y resultados /switch/gpu-timestamp/. Ambos opt-in pueden coexistir; no hace falta cambio FTP entre sondas. me1-drv0-interactive.cfg sigue ausente.',
 'El control F4-V1-T2592-ME1.nro no lee estos marcadores y conserva perfil/relojes. Si se mide: misma partida/camara, Original, diagnosticoOFF; marca y ventanas35-55/55-75/75-95s, cierre100s. No se atribuyen ganancias ni compatibilidad antes de recoger logs.',
 'La restauracion sigue PENDIENTE. Tras el cierre E4 recoge/verifica logs y ejecuta: python tools/sw2_ftp probe-profile --restore out/t2761/activation/receipt.json --output out/t2761/restoration. Revalida hashes y destinos libres; mueve ambos marcadores a .saved-T2761-applied mediante RNFR/RNTO sin borrar y restablece las tres ausencias originales. No se pide prueba esta noche.'
]
S.write_text(json.dumps(j,indent=2)+'\n')
print('PASS local consistency: two approved names/hashes, active marker bytes, interactive absence, exact pending restoration; 0 connections')
