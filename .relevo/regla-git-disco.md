# Reglas permanentes de ramas, worktrees y disco

Instrucción del usuario de 1 de diciembre de 2026. Sustituye la limpieza diaria de las 21:00 de la decisión #667. Las diez reglas de borrado anteriores siguen vigentes; esta instrucción no las deroga.

## A. Todo se sube

1. Ninguna tarea se cierra sin push verificado. El informe lleva en su primera línea: rama, commit y «push verificado» con el hash que devuelve `git ls-remote`. Vale para todos los repositorios que toque la tarea: proyecto, recompilador y driver.
2. Cada entrega, NRO o paquete aprobado, tiene su rama `entrega/<número>-<nombre>` en cada repositorio implicado, subida y verificada. Su recibo lista `repositorio → commit`. Los binarios no se suben: quedan en `out/` con su SHA256.
3. Primera tarea: subir todas las ramas locales con commits que no estén en el remoto, en el repositorio de `V:`, en los de WSL y en `C:\src`. Entregar la lista de `rama → hash remoto` y lo que no se haya podido subir.

## B. Worktrees

4. Un worktree fijo por ejecutor más uno de integración. Cada tarea es una rama nueva dentro de ese worktree, no una carpeta nueva. Lo mismo para el recompilador: un clon y ramas, no un clon por tarea. Las salidas van a `out/<tarea>`.
5. Las recetas y recibos citan commits y rutas bajo `out/`, nunca rutas dentro de un worktree.
6. Un worktree antiguo es retirable solo si su tarea está cerrada, su rama está subida con el mismo hash, el árbol está limpio y ningún recibo de un candidato vigente cita rutas suyas.

## C. Disco

7. Al subir cada entrega, y al empezar un turno si han pasado cuatro horas desde la última comprobación anotada, medir en solo lectura: espacio libre de `C:` y de `V:`, tamaño del disco virtual de WSL y `df -h /` dentro de WSL. Anotar hora y cifras en el registro.
8. Si `C:` o `V:` bajan de 20 GB, o hay más de diez worktrees retirables, preparar un lote. Para cada candidato: ruta absoluta resuelta, número de archivos, tamaño y motivo; añadir total y primeras y últimas rutas.
9. No se borra nada sin el sí del usuario. Pedir el lote en una sola petición. Tras su sí, retirar solo esas rutas exactas con `git worktree remove`, sin `--force` y sin `rm`; registrar el comando y lo liberado. Siguen en vigor las diez reglas de borrado del usuario.
10. Nunca son candidatos: `out/` y `.relevo` del proyecto; los NRO, ELF, mapas, recetas y recibos desde el 121; la imagen guest; el corpus; los logs de consola; cualquier cosa con cambios sin subir.
11. Si WSL tiene hueco pero `C:` no lo recupera, no apagar WSL ni compactar el disco virtual. Informar al usuario para que lo haga con el procedimiento de `out/t973`.

## D. Primer lote

12. Cuando termine el punto 3, preparar como primer lote los worktrees `out\wt-*` del 23 y 24 de noviembre que cumplan el punto 6.

## Alcance de las autorizaciones

La instrucción de subir las ramas autoriza su publicación; no autoriza borrar worktrees, descartar cambios ni borrar ramas. La preparación del lote es solo de lectura. El permiso de borrado de la limpieza anterior no se reutiliza para lotes nuevos.

Los worktrees `out\wt-*` se inventarían como posibles excepciones expresamente solicitadas en el punto 12; no se interpreta esa solicitud como permiso para borrar otros contenidos de `out/` ni los artefactos protegidos por el punto 10. Cualquier candidato que contenga elementos protegidos se excluye y se explica en el lote.

## Salidas de compilación y capturas

Ampliación de #761, 1 de diciembre de 2026, T1611 (normas de disco). Esta sección sustituye cualquier regla anterior contradictoria, incluidos los umbrales, las excepciones de borrado y la conservación de salidas. Las autorizaciones de hoy son puntuales y no crean permisos permanentes.

- Desde la próxima compilación autorizada, alojar los objetos temporales dentro de WSL, fuera de fuentes/worktrees y separados por tarea (por ejemplo `/tmp/me1-build/<tarea>/`). ELF, NRO, listados y mapas en `/mnt/v/masseffect/build/<tarea>/`; listados y ASM solo bajo demanda.
- Al cerrar, promover primero las entregas conservadas a `out/<entrega>` en V:, incluidos NRO, SHA256, receta y ELF con símbolos. Después borrar únicamente objetos y temporales propios en el sistema de archivos de WSL. Los finales en V:, incluidos listados/ASM solicitados y los de `/mnt/v/masseffect/build/<tarea>/`, se promueven o pasan a propuesta de retirada; no se borran sin autorización específica. Conservar entregas presentes en SD y las tres últimas; las demás pasan a propuesta de retirada, sin borrado automático.
- Guardar capturas y trazas en `V:`, comprimidas y con un índice que identifique tarea e hito. Si no tienen un hito abierto, pasan a propuesta de retirada.
- Mantener una sola copia canónica de NRO y datos en `V:`; no conservar copias en WSL ni paquetes para SD. Esto no sustituye los artefactos instalados en la consola.
- Borrado autónomo solo de objetos y temporales propios en el sistema de archivos de WSL, separados por tarea; quedan excluidos V: y los sistemas de archivos Windows accesibles desde WSL: resolver y validar rutas absolutas y enlaces, comprobar pertenencia exclusiva e inventariar cantidad de archivos y tamaño antes de borrar; informar de rutas, cantidad y bytes retirados. No autoriza borrar fuentes, worktrees, corpus, evidencias conservadas, `out/`, `.relevo` ni carpetas ajenas. Ante mezcla o duda, detener la limpieza. Cualquier otra retirada requiere simulación y autorización expresa, sin reutilizar permisos puntuales.
- Para proponer retirar worktrees anteriores al 1 de diciembre de 2026, exigir árbol limpio, remoto con el mismo hash y más de cinco días sin cambios. Para los que no nacieron de una tarea, bastan estas tres condiciones, sin exigir cierre de tarea ni otras restricciones anteriores. Esta sección no autoriza retirar ningún worktree. El lote de worktrees queda aparcado, sin retirar ninguno.
- Medir el espacio libre de `C:` y `V:` antes de compilar y en cada cierre. Menos de 40 GB libres en cualquiera bloquea la compilación y exige aviso y una lista de candidatos de retirada; no autoriza borrarlos.
- Medir diariamente el tamaño del VHDX de Ubuntu y de `out/`, conservando fecha y cifras para comparar. Investigar un crecimiento del VHDX superior a 5 GB respecto al control diario anterior. No apagar WSL ni compactar el VHDX como parte de estas operaciones.

- Puerta de identidad antes de compilar y entregar: por cada repositorio implicado, registrar ruta de fuentes, commit exacto, estado del árbol y hash remoto verificado. Por cada fuente realmente compilado, calcular su SHA256 y compararlo con el SHA256 de los bytes del blob obtenido del commit declarado para esa ruta en ese repositorio; registrar ambos hashes, ruta y resultado. Los hashes deben coincidir. Las fuentes compiladas deben corresponder al commit declarado; no aceptar cambios sin commit ni el HEAD de otro checkout. Conservar en el recibo repositorio → commit → artefactos y SHA256. Si las fuentes cambian durante la compilación, invalidar la entrega y resolver la discrepancia. Ampliación de #761 (T1658 y T1660): para objetos nuevos exigir recibo generado por la compilación (`scripts/compile_with_receipt.py` y `scripts/check_nro.py --provenance-manifest`) con fuentes, cabeceras y blobs Git, transformaciones/generador, comando y toolchain, hashes antes/después y hash del objeto realmente seleccionado al enlazar; distinguir igualdad fuente↔blob de vinculación fuente→objeto; los objetos heredados solo conservados por hash no acreditan fuente→objeto y cualquier cobertura incompleta impide PASS global enumerando lo que falta; no bastan listas de hashes editadas manualmente. Excepción diagnóstica (T1660): para perfil corregido y sonda nueva se aceptan recibos de compilación de los objetos nuevos/cambiados más lista explícita de heredados «conservados por hash, sin acreditar» con hash íntegro (`--diagnostic-delivery --visible-self-check`); la cobertura parcial impide PASS global (`PARTIAL_DIAGNOSTIC`), pero no bloquea la entrega diagnóstica si cumple las demás puertas y la autocomprobación visible. No recompilar heredados; cualquier necesidad de compilación completa requiere consulta previa indicando coste estimado de tiempo y disco.
- Autocomprobación visible y funcional en mediciones (ampliación de #761, T1658): toda medición o instrumentación en consola requiere autocomprobación visible y funcional; el profiler debe mostrar y registrar siempre su estado y el motivo de inactividad, fallo o cierre, y toda sonda debe emitir un registro inicial al arrancar y mostrar en pantalla su resultado o error manteniéndolo visible hasta que el usuario pulse un botón.
- Medir la duración real de la próxima compilación completa autorizada con este esquema de objetos WSL y finales en V:, registrando inicio y fin UTC, duración, comando, resultado, repositorios/commits y rutas de objetos y salidas. No lanzar una para medir ahora. VHDX separado aplazado: conservar sin ejecutar `out/build-disk-setup-20261201/`; solo retomarlo si ese tiempo medido resulta inaceptable. No crear, montar, formatear ni configurar discos ahora.
