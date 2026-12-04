from pathlib import Path
import hashlib,json
out=Path('out/t3159');out.mkdir(parents=True,exist_ok=True)
guide="""T3159 - BORRADOR LOCAL; NO INICIAR PRUEBA TODAVIA
Una sola sentada: (1) captura conjunta en Normandy con UNA sola marca; (2) control F4-V1-T2592-ME1.nro OFF; (3) T3143-overlap.nro OFF. No ejecutar otras sondas.
NRO: [PENDIENTE E2: nombre, SHA256 y SIZE del candidato conjunto validado].
Indicador durante el juego con menu cerrado: [PENDIENTE E3: textos literales de armado, captura, cierre, resultado y error].

Antes de la prueba, E4 confirma candidato/lector validados de extremo a extremo y legibilidad del indicador en la imagen final del banco. Preparar y verificar los marcadores exactos confirmados por E2/E3; no heredar los de T3125 por suposicion. Guardar originales para restaurarlos. No dar salida hasta recibo FTP y SIZE correctos.

1. Arrancar desde menu inicial y cargar el guardado acordado de Normandy. Mantener camara y personaje inmoviles, ajustes y relojes efectivos acordados; diagnostico OFF, nunca L3+R3. No activar ninguna captura adicional.
2. Comprobar el estado inicial del indicador confirmado. Abrir HUD con ZL+ZR+Minus 1 s; Opciones > Marcar tramo [A] UNA vez; cerrar HUD con B. No volver a marcar para reconocer ni rearmar.
3. Observar el indicador con el menu cerrado. La duracion, condicion de fin y textos exactos quedan pendientes del candidato validado; no aplicar una espera heredada de 100 s ni un numero de cuadros supuesto. Anotar o conservar imagen del resultado/error. No atribuir un estado de escena desconocida a una carga incorrecta sin evidencia.
4. Al terminar o ante error, soltar botones y pulsar + y - juntos; esperar regreso al lanzador y comunicar cierre. No HOME, apagado ni repeticion automatica. Conservar tambien capturas parciales y errores.

E4 recoge el run exacto por build/run, incluidos datos CP conjuntos, telemetria, marca, cierre y todos los logs/parciales. Lista exacta de archivos y comando del lector: [PENDIENTE E2/E3]. Buscar fallback fuera de /me1/runs solo donde lo confirme el productor. Archivo ausente no equivale a coste cero.
Verificar tamanos/hashes antes de archivar el run terminado mediante RNFR/RNTO a /me1/runs-old. Restaurar bytes originales o ausencia de todos los marcadores y cerrar FTP. Comunicar rutas exactas del run y recibo para el lector.
La captura conjunta debe explicar el cuadro completo: esperas del principal por tipo y CPU de todos los hilos del juego en los mismos cortes RV_FRAME. Conservar listas separadas de tickets admitidos y efectivamente esperados; senalar asociaciones ambiguas/incompletas, perdidas y tiempo sin atribuir. No convertir ausencia en cero ni equiparar ticket/WaitGpuIdle con ejecucion GPU.

TRAS LA CAPTURA CONJUNTA, en la misma sentada:
E4 recoge/verifica el run cerrado y restaura la configuracion exacta OFF antes de dar salida al control: calibration.enable, autobench.cfg, me1-r0v3.cfg, me1-r0v3.scene y me1-gpu-scale.cfg ausentes. Revisar tambien cualquier marcador nuevo del candidato conjunto confirmado por E2. Conservar los originales y no inferir ausencia desde recibos antiguos.
Control: abrir F4-V1-T2592-ME1.nro (SHA ff2f8ba0, SIZE 122683448). Desde menu inicial cargar el mismo guardado de Normandy; mantener camara/personaje, modo dock/portatil, alimentacion, ajustes y relojes efectivos. Diagnostico OFF, nunca L3+R3. Abrir HUD con ZL+ZR+Minus 1 s; Opciones > Marcar tramo [A] UNA vez; cerrar HUD con B antes de 5 s; esperar 100 s inmovil. Soltar botones y cerrar con + y - juntos; esperar lanzador.
T3143: abrir T3143-overlap.nro (SHA db461d74, SIZE 122708024) y repetir exactamente el protocolo del control, con los mismos marcadores ausentes y diagnostico OFF. Esta marca es la del tramo de rendimiento, no otra captura conjunta.
Comparacion control/T3143: ventanas 35-55/55-75/75-95 s; continuidad incluidos bordes, cadencia <=7 s, cobertura >=6 s, intervalos completos sin interpolacion ni seleccion por costes. Anotar pausas, cargas, entradas y cambios de reloj. Recoger todos los logs de ambos runs; medir pared y CPU principal/CP por frame. No atribuir una mejora fisica desde evidencia de banco o desde la captura diagnostica.
Al terminar las tres ejecuciones, restaurar todos los bytes/ausencias originales y cerrar FTP. La subida no acredita ganancia. Xbox puede continuar durante esta preparacion local; coordinar una sola conexion para la futura entrega sin perder su checkpoint.
Esta guia sustituira GUIA-T3151 en SD SOLO junto al candidato conjunto validado de extremo a extremo y su lector. Nombre, textos de indicador, inventario de streams y marcadores nuevos siguen reservados para confirmacion E2/E3.
"""
p=out/'GUIA-T3159.borrador.txt';p.write_text(guide,encoding='utf-8');print(p,hashlib.sha256(p.read_bytes()).hexdigest()[:8],p.stat().st_size)
