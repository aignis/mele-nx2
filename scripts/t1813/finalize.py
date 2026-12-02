"""Update morning instructions only after confirmed SIZE and live SD inventory."""
from pathlib import Path
import json,datetime,shutil
out=Path('V:/masseffect/me1-sw2/out/night-20261201'); r=json.loads((out/'upload-receipt-I02.json').read_text())
assert r['verification'] and r['remote_size']==190664760 and r['sd_new_count']<=10
assert not any(x.startswith('I03-') for x in r['sd_new_candidates']), 'Reconcile I03 already present before editing'
p=out/'STATUS.md'; s=p.read_text(encoding='utf-8'); start=s.index('- SD **'); end=s.index('- E3 T1800:',start)
s=s[:start]+'''- SD **6/10** con SIZE verificado: N01, M01, N02, N03, I01 e I02. I02 SHA256 4bbbc087d915b8c7fe9faf4e210cd9fdc41dc897b0869e9719302c7c54470f6b, SIZE190664760; recibo upload-receipt-I02.json e inventario sd-list-I02.json. Revision, arranque e ISA ligados al binario; PARTIAL_DIAGNOSTIC, sin validacion fisica.
- MANANA vigente:133 -> I01 -> I02; detener ante cualquier fallo. I03 solo se anade cuando este subido. N01/M01/N02/N03 opcionales, conservando instrucciones y limites; sin atribucion de FPS ni promesa de estabilidad.
'''+s[end:]
s+='\n- T1813 '+datetime.datetime.now(datetime.timezone.utc).isoformat()+': I02 entregado por tools/sw2_ftp en una conexion con inventario SD; SIZE190664760 PASS, sin RETR del NRO, compilacion ni bancos repetidos. Cupo real6/10. Ruta133 -> I01 -> I02; I03 no subido. Disco C266,93GiB/V312,05GiB libres; WSL /750GiB disponibles; VHDX227875487744bytes.\n'
p.write_text(s,encoding='utf-8')
(out/'MANANA.md').write_text('''# Pruebas de la manana

Ruta corta: 133 -> I01 -> I02. Misma configuracion, CPU de fabrica 998 MHz, mismo guardado y punto en Normandy; permanecer quieto 60 segundos tras aparecer la escena. Detener ante cualquier fallo.

1. /switch/133-savedata-names-ME1.nro: referencia. Si falla, detener.
2. /switch/I01-dispatch-control-ME1.nro: control sobre133 con todas las DMB conservadas y contador1a+hash1b. No permite atribuir ganancia individual al contador o hash. Si falla, detener.
3. /switch/I02-quota-native-ME1.nro: I01 mas bypass de cuota indirecta en modo preemptive; conserva cooperativo, gates y cuatro DMB. Si falla, detener.

I03 solo se anade cuando este subido y verificado; no forma parte de esta ruta.

Opcionales, fuera de la ruta corta y sin sustituir un paso fallido:
- /switch/N01-139-no-stack-dmb-ME1.nro y /switch/M01-140-no-corpus-dmb-ME1.nro debilitan barreras; equivalencia TSO no acreditada.
- /switch/N02-indirect-counter-ME1.nro: N01 mas contador1a condicionado. Si falla N02, no ejecutar N03.
- /switch/N03-indirect-hash-ME1.nro: N02 mas hash1b inmutable, comparacion completa de clave y fallback binario tras16 sondas. +1MiB RO puede perjudicar localidad; sin cambios de cuota.

Anotar nombre, paso, si cargo, aspecto y cifras visibles del overlay. Confirmar fin de prueba antes de recoger logs; no hacen falta fotos ni cronometraje de FPS. Sin requisito de FPS del loader2. PARTIAL_DIAGNOSTIC por procedencia heredada incompleta; puertas estaticas no acreditan estabilidad fisica ni beneficio. No atribuir FPS ni prometer estabilidad.

Cupo real tras I02:6/10 NRO nuevos, listado SD en sd-list-I02.json. Recibo upload-receipt-I02.json: SIZE remoto190664760; SHA256 4bbbc087d915b8c7fe9faf4e210cd9fdc41dc897b0869e9719302c7c54470f6b. Recibos anteriores conservados. Laboratorio renderer separado.
''',encoding='utf-8')
dest=Path('scripts/t1813/publication'); dest.mkdir(exist_ok=True)
for name in ['STATUS.md','MANANA.md','upload-receipt-I02.json','sd-list-I02.json']: shutil.copy2(out/name,dest/name)
print('PUBLICATION_UPDATED',r['sd_new_count'])
