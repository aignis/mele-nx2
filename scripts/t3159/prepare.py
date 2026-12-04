from pathlib import Path
import hashlib,json
out=Path('out/t3159');out.mkdir(parents=True,exist_ok=True)
guide="""T3159 - BORRADOR LOCAL; NO INICIAR PRUEBA TODAVIA
Una ejecucion en Normandy y UNA sola marca. No ejecutar control, T3143 ni otras sondas en esta peticion.
NRO: [PENDIENTE E2: nombre, SHA256 y SIZE del candidato conjunto validado].
Indicador durante el juego con menu cerrado: [PENDIENTE E3: textos literales de armado, captura, cierre, resultado y error].

Antes de la prueba, E4 confirma candidato/lector validados de extremo a extremo y legibilidad del indicador en la imagen final del banco. Preparar y verificar los marcadores exactos confirmados por E2/E3; no heredar los de T3125 por suposicion. Guardar originales para restaurarlos. No dar salida hasta recibo FTP y SIZE correctos.

1. Arrancar desde menu inicial y cargar el guardado acordado de Normandy. Mantener camara y personaje inmoviles, ajustes y relojes efectivos acordados; diagnostico OFF, nunca L3+R3. No activar ninguna captura adicional.
2. Comprobar el estado inicial del indicador confirmado. Abrir HUD con ZL+ZR+Minus 1 s; Opciones > Marcar tramo [A] UNA vez; cerrar HUD con B. No volver a marcar para reconocer ni rearmar.
3. Observar el indicador con el menu cerrado. La duracion, condicion de fin y textos exactos quedan pendientes del candidato validado; no aplicar una espera heredada de 100 s ni un numero de cuadros supuesto. Anotar o conservar imagen del resultado/error. No atribuir un estado de escena desconocida a una carga incorrecta sin evidencia.
4. Al terminar o ante error, soltar botones y pulsar + y - juntos; esperar regreso al lanzador y comunicar cierre. No HOME, apagado ni repeticion automatica. Conservar tambien capturas parciales y errores.

E4 recoge el run exacto por build/run, incluidos datos CP conjuntos, telemetria, marca, cierre y todos los logs/parciales. Lista exacta de archivos y comando del lector: [PENDIENTE E2/E3]. Buscar fallback fuera de /me1/runs solo donde lo confirme el productor. Archivo ausente no equivale a coste cero.
Verificar tamanos/hashes antes de archivar el run terminado mediante RNFR/RNTO a /me1/runs-old. Restaurar bytes originales o ausencia de todos los marcadores y cerrar FTP. Comunicar rutas exactas del run y recibo para el lector.
Esta guia sustituira GUIA-T3151 en SD SOLO junto al candidato validado; T3143 queda disponible para comparacion posterior. Xbox puede continuar durante la preparacion local.
"""
p=out/'GUIA-T3159.borrador.txt';p.write_text(guide,encoding='utf-8');print(p,hashlib.sha256(p.read_bytes()).hexdigest()[:8],p.stat().st_size)
