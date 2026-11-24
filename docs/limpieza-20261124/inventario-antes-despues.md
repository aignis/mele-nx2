# Inventario de limpieza ? provisional, 24-11-2026 10:16 CET

No se ha retirado ning?n worktree, rama, archivo, corpus ni evidencia. La limpieza queda pendiente de las declaraciones E1/E3/E4, de examinar commits exclusivos/dependencias y de un bundle verificado por candidato. `git bundle verify` y `git bundle list-heads` son obligatorios antes de retirar; se guardar?n bajo `out/backups/limpieza-20261124/`. No se ha creado bundle para una retirada inexistente.

## Inventario y protecci?n

- `windows-worktrees-status.json`: 86 worktrees registrados y estado de cada ruta; propietario, finalidad, commits exclusivos, respaldo y dependencias figuran sin verificar cuando no hay evidencia. Los cuatro de Relevo se conservan para gesti?n por la app. La ruta Relevo `me1-sw2-f2c060` existe pero su metadato Git falla; no interpretar `prunable` de WSL como autorizaci?n para borrarla.
- `inventario-ext4.json`: 199 directorios directos y repositorios `.git` hasta un nivel adicional en `/home/icasula`; propietario deducido del prefijo solo como pista, no confirmaci?n. Conservados todos. Hay artefactos y recetas dependientes en los ?rboles E2/E3/E4, incluido el archivo #5047 y el ELF 07.
- `windows-refs-nativo.txt`, `local-refs.txt`, `windows-stashes-nativo.txt`, `windows-raiz-status.txt` y `windows-raiz-ignored.txt` guardan la fotograf?a; `processes.txt` registra procesos observados con rutas del proyecto. Los dos stashes se conservan.
- Los diez cambios preexistentes de la ra?z se conservan sin atribuci?n; `docs/limpieza-20261124/` es adicional y pertenece a los informes en curso. No se ha stageado ninguno.
- `integration/me1` local Windows: `81575e604c40558178c1f7ef52dd61b8a2e51861`; `origin/integration/me1`: `1227c8e790a847cee439e9d31a9dfeacd9105892`; 07 remoto `bbceac06162b74d53a2adcdde35a024abaef86ed`; 08 local `c4e3bc2c80dd90fa82fe462cac30b766a4153a52`, sin publicaci?n remota. No se han movido referencias de integraci?n.

## Puerta 08

PID QEMU `53418` termin?; no se repiti?. Log `/home/icasula/e2-08-formal-20261124/formal-run/gate/0/qemu.log`, SHA-256 `2c0994a09a711670fb4b472f7a643f10966313ba32fddd606082951af617bcb0`; resultado adjunto. IME a 480,759861 s, 3.186 submits/presents, 0 violaciones y errores, sin contaminaci?n; c?digo 124 al parar en IME. El resultado no valida GPU real ni equivale a un NRO construido.

## Remotas, recuperaci?n e incidencias

No hay ramas remotas propuestas para borrar: a?n no se han acreditado equivalencia y respaldo por rama. Nunca se eliminar?n en esta tarea. Para una retirada futura: bundle con refs identificadas, `git bundle verify`, listar refs con `git bundle list-heads`, verificar parches integrados con `git cherry`/patch-id y dependencias; restaurar con `git fetch <bundle> <ref>:<ref-local>` en un repositorio apropiado. Usar `git worktree remove` y `git branch -d` solo tras las comprobaciones, nunca sobre Relevo.

Incidencia: se cre? el worktree aislado `/home/icasula/e2-cleanup-inventory` antes de leer el texto completo de #545, que proh?be abrir worktrees durante el inventario; se conserva y no se crear?n m?s. Pendiente recibir y consolidar inventarios de E1, E3 y E4, atribuciones expl?citas y pruebas de respaldo; por tanto esta fotograf?a no autoriza ninguna retirada.
