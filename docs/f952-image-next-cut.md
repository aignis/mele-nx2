# Próximo corte f952 hacia imágenes y draws

E3 retoma exclusivamente shadPS4 por #384. El A/B histórico está detenido,
con nota en e3/video-plane-ab. No se integró ni ejecutó ese banco.

## Resultado de este corte

Se revisaron, sin modificarlos, los informes CUT-REPORT, VISUAL-TARGET-SPEC,
NEXT-BLOCKER y VMA-DIAGNOSTIC de out/e2-fastclear. El main actual construye
MemoryManager, Instance, Scheduler, Liverpool y Rasterizer reales y termina
con `_Exit(0)` tras consultar regiones; no mapea ni evalúa el cierre. El log
vma-diagnostic confirma `combined=0 rt=0 cmask=1` y `no_map_attempted=1`.
Esto es diagnóstico de construcción/VMA, no P0 ni prueba de imagen.
El Investigador mantiene la investigación del hueco Windows; E3 no la duplica.

`renderer/offscreen/f952_linear_readback.h` aporta un helper propio que usa
Image::Transit, copyImageToBuffer, barrera transfer→host y Scheduler::Finish
de f952ac205b8b31f52e47c37a15e0b22b9558f2aa. Produce RGBA compacto desde la
imagen Vulkan, sin descargar al backing guest. El llamador debe aportar un
buffer exclusivo TRANSFER_DST, enlazado en offset cero, mapeado, con propiedades
HOST_VISIBLE|HOST_COHERENT acreditadas a partir de su asignación real. Los flags
del argumento son contrato del llamador, no introspección automática del buffer.
Image::Transit conserva el seguimiento de estado; la siguiente operación
upstream deberá transicionar de nuevo según su uso. No restaura estado a mano.

Rechaza formatos distintos de R8G8B8A8_UNORM, profundidad, compresión, MSAA,
múltiples capas/mips, dimensiones vacías, capacidad insuficiente y staging no
coherente. La restricción es deliberada: registrar ImageInfo y formato real
antes de usarlo; no reinterpretar BGRA, sRGB ni otro formato como RGBA.
No usar el helper durante acceso concurrente a caché/scheduler. Si Finish
falla, conservar staging vivo y abandonar ese scheduler: no reutilizar comandos
ni liberar recursos que puedan seguir pendientes. No incluye asignador staging.

Verificación: script check_f952_linear_readback.py, compilación de un TU que
toma la dirección del helper para forzar su compilación, con cierre de flags
del image.cpp del árbol CMake f952. Solo escribe en el directorio --out nuevo.
No recompila, enlaza ni modifica el target de E2. Evidencia local:
out/e3-f952-image-readback/compile-v2/result.json y compile.log.
No se acredita enlace, GPU, invalidación no coherente, PNG, fast clear ni draw.

## Relevo propuesto para E2, tras acuerdo del orquestador

1. Conservar el target y los logs existentes; no reiniciar ni modificar el
diagnóstico hasta recibir la solución/recomendación del Investigador. Una vez
resuelta, verificar VMA libre continua y mapa único RT+CMASK
[0x7fd50000,0x80550000); EOP y decoy por separado. Acreditar aliases y permisos
reales. Ningún desplazamiento de direcciones ni liberación externa improvisada.
2. Preparar en una copia de su target la asignación staging con memoria coherente
real, registrar buffer, propiedades, capacidad y vida útil. Obtener la imagen
desde Rasterizer::GetTextureCache(), usando el mismo ImageId/desc que EFC.
Registrar ImageInfo completo, backing, image_uid y formato. Integrar el helper
solo si cumple su contrato; E3 revisará el diff antes de compartir archivos.
3. Preparar X con Image::Clear y el clear value calculado por la ruta upstream;
leerlo con el helper y conservar bytes completos, hash y PNG visible. Esta
preparación es explícita del banco, no un productor capturado ni un draw.
Mantener una única TextureCache durante P0→N1→P1 y posteriores negativos.
4. Ejecutar N1 sin fill y P1 con DMA fill de CMASK vía Liverpool/BufferCache,
seguido por draw EFC real (FilterDraw→EliminateFastClear→Image::Clear). Registrar
la ruta, metadata antes/después y cero escrituras CPU al RT. Calcular el color
esperado desde el formato/swizzle real y clear words, con referencia separada.
Comparar 1920x1080; conservar también filas almacenadas hasta 1088 cuando esa
sea la extensión real, sin confundir pitch guest con stride del readback.
5. Restaurar y acreditar X antes de N2/base incorrecta y N3/FAST_CLEAR=0.
Solo cerrar con diferencias por canal, hashes, PNG revisados y cierres correctos.

El orden evita que E2 y E3 editen el mismo main o árbol compartido. E2 puede
asumir asignación, registro, exportación y matriz de casos; E3 conserva revisión
de integración gráfica y coordinación del avance upstream. Estos pasos todavía
no se han encargado mediante escritura a otro agente ni ejecutado.

## Gate posterior hacia draw

Primero aceptar P1 y los negativos con readback, coherencia y cierre. Después,
un draw sintético con VS/PS propios por PipelineCache y Rasterizer de la misma
revisión, con imagen de destino y oráculo independientes. EFC filtra el draw y
lo sustituye por clear: su éxito no acreditará compilación ni rasterización de
VS/PS, framebuffer del juego, presentación o Horizon. No reutilizar renderer
histórico ni shaders extraídos para convertir ese gate en un supuesto frame.

Comando de comprobación (desde entorno VS x64):

    python scripts/check_f952_linear_readback.py --source V:/masseffect/me1-sw2/out/e3-fastclear-cmake/source --build V:/masseffect/me1-sw2/out/e3-fastclear-cmake/build --out V:/masseffect/me1-sw2/out/e3-f952-image-readback/compile-v2

La evidencia y objetos quedan locales. Solo helper, script y documentación se
publican en e3/f952-image-readback; no se copian capturas ni código del juego.
