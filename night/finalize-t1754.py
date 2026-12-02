from pathlib import Path
import json,subprocess,os
root=Path('/mnt/v/masseffect/me1-sw2'); out=root/'out/night-20261201'
r=json.loads((out/'upload-receipt-t1754.json').read_text())
assert r['complete'] and len(r['files'])==2
assert all(f['published'] and f['remote_size']==f['bytes']==189616184 for f in r['files'])
p=out/'MANANA.md'
p.write_text('''# Pruebas de la mañana — lote nocturno

Entregados y verificados: 2/10 NRO nuevos. Recibo: upload-receipt-t1754.json; SIZE remoto 189616184 bytes por candidato. Puertas de revisión, arranque estático e ISA aprobadas para los hashes ccc04f16 y 688ddaef. Estabilidad física y rendimiento pendientes; procedencia heredada parcial (PARTIAL_DIAGNOSTIC).

Orden obligatorio: 133 → N01 → M01. Misma configuración, CPU de fábrica 998 MHz, mismo guardado y punto en Normandy; cargar con el mando habitual y permanecer quieto 60 segundos tras aparecer la escena.

1. Referencia: /switch/133-savedata-names-ME1.nro. Si no carga o se ve distinto de la referencia conocida, detener comparación.
2. /switch/N01-139-no-stack-dmb-ME1.nro: diagnóstico 139. Retira DMB de pila identificada; un puntero de pila puede escapar y compartirse. Riesgo de cierre o corrupción visual por orden debilitado; arranque físico pendiente.
3. /switch/M01-140-no-corpus-dmb-ME1.nro: SOLO MEDICIÓN, aislado, no acumulativo. Retira todas las DMB del corpus; debilita accesos compartidos/no alineados y fences. Riesgo de cierre y corrupción visual; no acredita TSO ni estabilidad. Nunca combinar variantes.

Si un candidato se cierra, no repetirlo: anotar nombre y paso. Comunicar nombre, si cargó, si se ve bien y cifras visibles del overlay. Confirmar fin de prueba; el equipo recoge y archiva los logs mediante tools/sw2_ftp después, nunca con el run activo. No hacen falta fotos ni cronometraje de FPS.

No hay laboratorio renderer ni otros candidatos entregados todavía. Sus opciones deberán arrancar OFF; se documentarán al entregarse. No usar nombres hipotéticos ni intentos rechazados. No atribuir rendimiento ni equivalencia de memoria a QEMU.
''')
for d in ['139-no-stack-dmb','140-no-corpus-dmb']:
 p=root/'out'/d/'INSTRUCCIONES.txt'; lines=p.read_text().splitlines(); lines[0]=lines[0].replace('Nombre remoto reservado:','Nombre remoto entregado:').replace('NO SUBIDO.','SUBIDO, SIZE verificado.').replace('0/10','2/10'); lines[-1]='Puertas aprobadas para este hash; recibo out/night-20261201/upload-receipt-t1754.json. Orden 133 -> N01 -> M01.'; p.write_text('\n'.join(lines)+'\n')
repo='/home/icasula/e1-spin-fastpath/src'; env=os.environ.copy(); env['GIT_INDEX_FILE']=str(out/'git-index-t1754')
def git(*args,input=None): return subprocess.check_output(['git','-C',repo,*args],input=input,env=env).decode().strip()
parent='c4e7b1649c6ae3c54d13b13deb2442dc7e2f4f84'; git('read-tree',parent)
paths=[out/n for n in ['MANANA.md','upload-manifest-t1754.json','upload-receipt-t1754.json','gates-t1754.json','finalize-t1754.py']]+[root/'out'/d/'INSTRUCCIONES.txt' for d in ['139-no-stack-dmb','140-no-corpus-dmb']]
for p in paths:
 obj=git('hash-object','-w','--stdin',input=p.read_bytes()); git('update-index','--add','--cacheinfo','100644',obj,str(p.relative_to(root)))
c=git('commit-tree',git('write-tree'),'-p',parent,input=b'T1754: deliver approved N01 and M01 with remote SIZE receipts\n'); branch='entrega/1754-upload139-140'; git('update-ref','refs/heads/'+branch,c); print(git('push','origin','refs/heads/'+branch+':refs/heads/'+branch)); remote=git('ls-remote','origin','refs/heads/'+branch); assert remote.split()[0]==c
(out/'publication-t1754.json').write_text(json.dumps(dict(branch=branch,commit=c,remote=remote),indent=2)); print(c,remote)
