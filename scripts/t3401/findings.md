# T3401: cobertura de sondeos en F4-V1+T2592

Reproducción: ejecutar en WSL `python3 scripts/t3401/audit.py` y después `python3 scripts/t3401/objects.py`. Salida: `out/t3401/evidence.json`, funciones fuente y disassemblies de objetos seleccionados. Solo lectura; no modifica corpus, runtime, NRO ni ficheros de E1. Base integration/me1 cb5ed018. Selección física: out/t3264/link-selection.json; control conservado T3374/T3264, SHA256 92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f.

Hallazgo: cero relocaciones CALL26 a lift_spin_yield_asm en todos los objetos code_NNN.o seleccionados. La presencia del helper enlazado y los 4277 sitios históricos NO acreditan aplicación de la política genérica al corpus F4. Los once sitios de T3395 son accesos audio, no once backedges. Sus funciones no contienen ticks en fuente ni objeto. El detector reejecutado no identifica SCC admisible en esas funciones. La cobertura de orden de memoria audio procede de T2423, independientemente de spin.

Objetos contrastados por SHA256 contra selección:
- out/t2423-audio-order/code_124.o: 49c3571d3ef09a4c0fca419e7c5efc52c460204179b32a78db2219951df9b825.
- out/t2354-f41/thor/code_135.o: 8d9b843da6be9d514f257d1e09e47936596fcb0ad5a6e83225fc7d030df5f3eb.
- out/t2309-f3/lift_spin_yield.o: 5dc299619d2494881ed90b708dab3cb96d124fb406e327b917616a9801880bcd.
- out/t3192-build/lift_threads.o: c0425e75da7b55de36765777824cdb61a7dc782a53a560d73a7e74d64b45e713.

Política por sitio de T3395 (B sigue siendo dinámico; igualdad de offsets no acredita identidad entre instancias):

| PC guest | Campo / operación | Cobertura y política necesaria |
|---|---|---|
| 5eb741 | B+94 u32 publica 1, fn5eb4f0 | STLR/fallback DMB ISH+STR acreditado; conservar release; ciclo vuelve a 5eb73f atravesando llamadas, fuera del detector. |
| 5eb7c7 | B+94 u32 publica 1, fn5eb7b0 | STLR/fallback acreditado; conservar release; no tick ni SCC admisible. |
| 5eb8f2 | B+94 u32 publica 1, fn5eb8a0 | STLR/fallback acreditado; conservar release; no tick ni SCC admisible. |
| 5eba9e | B+94 u32 observa, entrada fn5eba90 | LDAPR/fallback LDR+DMB ISHLD acreditado; conservar acquire; es prueba de entrada, no backedge por sí sola. |
| 5ebb05 | B+94 u32 observa, fn5eba90 | LDAPR/fallback acreditado; 5ebb0c→5ebac0 atraviesa llamadas 5ebac3,5ebae1,5ebb00; fuera del detector. Conservar acquire antes de payload. |
| 5ebb56 | B+94 u32 observa, fn5eba90 | LDAPR/fallback acreditado; 5ebb5d→5ebac0 atraviesa llamadas, aritmética y escrituras; fuera del detector. Conservar acquire. |
| 5eb948 | B+66 byte publica, fn5eb940 | STLRB acreditado; conservar release de parada/control. Sin tick. |
| 5ebae6 | B+66 byte observa, fn5eba90 | LDAPRB acreditado; conservar acquire; pertenece a ciclo con llamadas, sin tick. |
| 5eb890 | B+58 u64 publica, fn5eb890 | STLR/fallback acreditado; conservar release y contrato de alineación/vida. No backedge. |
| 5eb8de | B+58 u64 publica, fn5eb8a0 | STLR/fallback acreditado; conservar release; no tick. |
| 5ebb1a | B+58 u64 observa para ADD RSI, fn5eba90 | LDAPR/fallback acreditado; conservar acquire. ADD guest excluye este tramo de la política escalar de sondeo. |

Anillo dibujado: 6a29c7→6a29a0 sí resulta reconocido por call-free-read-SCC-backedge-v1. SCC contiene 6a29a0/a5/a9/b8/c2: el camino que salta la llamada indirecta 6a29b5 mantiene un ciclo admisible; una rama alternativa con llamada no elimina ese ciclo. En la selección actual no está instrumentado. 6a2980 y 6a29b8 cargan +60 mediante LDR ordinario; 6a29bc lee +50 ordinario. DMB ISH de MFENCE 6a29d1 precede publicación 6a29d4 a +50, pero no adquiere la posición consumida antes de reutilizar backing. Política necesaria: adquirir posición consumida en el productor, adquirir posición publicada en consumidor y publicar posición consumida con release después de leer payload. Escritor/alias de +60 pendiente: no se acredita pareja completa ni se implementa variante. Un tick de progreso sería una decisión separada y no resolvería visibilidad.

Mecanismo nativo acreditado en helper seleccionado: fast path consulta TLS lift_preemptive_mode y lift_native_spin_left; contador inicial/reset 64, decremento cuando >1 y ISB antes del retorno. Slow path conserva registros y llama lift_spin_yield_c; en nativo reinicia contador, aumenta backoff y llama native_pause: primeras rondas yield con migración; luego sleep 50 us, desde ronda64 100 us. Entrada HLE reinicia streak/contador. ISB no es acquire/release de datos; yield/sleep no establece protocolo con la dirección guest sondeada. Los atomics internos de contadores no adquieren la publicación guest. Nada de ello se ejecuta por estos backedges si no existe llamada inyectada.

Límites: acreditada presencia de instrucciones y hashes seleccionados; ausente instrumentación spin genérica del corpus seleccionado y acquire del poll del anillo; indeterminados alias entre productores/consumidores, cobertura completa de accesos, necesidad de orden acumulativo RCsc en relays y relación de PCs con labels CP. No atribuir CP a code_216 por nombre de sonda. Mantener T2423 y exigir parejas reales antes de reducir barreras; LDAPR RCpc podría requerir LDAR/DMB para protocolo acumulativo, aún sin demostrar. Ningún PASS global #127 ni mejora física.

Bancos reutilizados: out/t2423-audio-order/bank.json PASS, once sitios y 1408 estados; compara plantillas nativas/QEMU y publicación, no demuestra todos los reordenamientos físicos. tests/spin_yield documenta detector y preservación ABI; su fixture cooperativa no prueba ejecución nativa de estos sitios. Se ejecuta test_detection.py como control sintáctico actual. No reconstrucción ni nueva petición de consola. No se genera N1.4; T3393 permanece pausado.
