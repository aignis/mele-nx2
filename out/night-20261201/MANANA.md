# Pruebas de la manana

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

T1818: I03 entregado /switch/I03-immutable-fastpath-ME1.nro; SIZE190664760 PASS, NRO6fdb49be. Review/arranque/ISA ligados al candidato. Cupo real7/10, sd-list-I03.json. Ruta vigente de cuatro ejecuciones:133 -> I01 -> I02 -> I03; detener ante cualquier fallo. Sustituye rutas anteriores. Demas candidatos opcionales, limites conservados; PARTIAL_DIAGNOSTIC, sin acreditar estabilidad fisica ni rendimiento. Recibo upload-receipt-I03.json.
