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

- Desde la próxima compilación, usar `/build/<tarea>` en un VHDX separado alojado en `V:`, con un máximo de 150 GB; al llenarse, la compilación falla sin desbordar a `C:`; nunca compilar en `/home` ni en worktrees. El usuario realiza el montaje solo si exige permisos de administrador; la viabilidad del montaje sigue pendiente del inventario. Esta norma no autoriza crear ni montar el disco. Alternativa: finales en `/mnt/v/masseffect/build/<tarea>` y únicamente objetos de compilación en WSL.
- Generar listados y ASM solo bajo demanda y retirarlos al cerrar la tarea. Al cerrar la tarea, vaciar el propio `/build/<tarea>` después de promover el NRO, su SHA256, la receta y el ELF con símbolos a `out/<entrega>` en `V:`. Conservar las entregas presentes en SD y las tres últimas; las demás pasan a una propuesta de retirada, sin borrado automático.
- Guardar capturas y trazas en `V:`, comprimidas y con un índice que identifique tarea e hito. Si no tienen un hito abierto, pasan a propuesta de retirada.
- Mantener una sola copia canónica de NRO y datos en `V:`; no conservar copias en WSL ni paquetes para SD. Esto no sustituye los artefactos instalados en la consola.
- Solo se permite el borrado autónomo del propio `/build/<tarea>`, después de resolver y validar la ruta absoluta y comprobar que el destino pertenece a esa tarea. Informar de la ruta, el número de archivos y el tamaño retirado. Cualquier otra retirada requiere una simulación con rutas, número de archivos y tamaño, seguida de autorización expresa; no reutilizar permisos puntuales.
- Para proponer retirar worktrees anteriores al 1 de diciembre de 2026, exigir árbol limpio, remoto con el mismo hash y más de cinco días sin cambios. Para los que no nacieron de una tarea, bastan estas tres condiciones, sin exigir cierre de tarea ni otras restricciones anteriores. Esta sección no autoriza retirar ningún worktree.
- Medir el espacio libre de `C:` y `V:` antes de compilar y en cada cierre. Menos de 40 GB libres en cualquiera bloquea la compilación y exige aviso y una lista de candidatos de retirada; no autoriza borrarlos.
- Medir diariamente el tamaño del VHDX de Ubuntu y de `out/`, conservando fecha y cifras para comparar. Investigar un crecimiento del VHDX superior a 5 GB respecto al control diario anterior. No apagar WSL ni compactar el VHDX como parte de estas operaciones.
