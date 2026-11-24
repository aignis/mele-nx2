# Inventario de limpieza ? 24-11-2026 10:25 CET

No se ha retirado ning?n worktree, rama, archivo, corpus ni evidencia. La limpieza queda pendiente de las declaraciones E1/E3/E4, de examinar commits exclusivos/dependencias y de un bundle verificado por candidato. `git bundle verify` y `git bundle list-heads` son obligatorios antes de retirar; se guardar?n bajo `out/backups/limpieza-20261124/`. El lote de referencias propuesto tiene bundle verificado; no se ha retirado ninguna referencia.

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

Incidencia: se cre? el worktree aislado `/home/icasula/e2-cleanup-inventory` antes de leer el texto completo de #545, que proh?be abrir worktrees durante el inventario; se conserva y no se crear?n m?s. Los inventarios E1 y E3 se consolidan abajo. E4 y la atribuci?n definitiva de los diez cambios de ra?z siguen pendientes; esta fotograf?a no autoriza ninguna retirada.

## Consolidaci?n E1 y E3

- E1 `ee221f93`: [inventario-e1.md](inventario-e1.md), SHA-256 `e823e0f84e56ecd7226afaca6cc7bb4ea2e21e222b1880a6cb776bdd476578ba`; ancestro del remoto `origin/e1/t8-native-wake-opt` observado en `171db185`. Preserva A/B, fuentes compartidas, corpus y evidencias.
- E3 `2d119096`: [inventario-e3.md](inventario-e3.md), SHA-256 `fdbcf0f98b23cf1404230b21f03a22beca5f7d099c50064523c272c39bfbf544`; ancestro del remoto `origin/e3/windows-d09-fallback-20261124` observado en `3463f295`. Conserva bancos, capturas, builds y upstream modificado.
- Comprobaci?n de rutas literales en [rutas-e1-e3.json](rutas-e1-e3.json): 8/8 E1 y 91/91 E3 existentes en el entorno WSL; no cubre patrones, rutas Windows C: ni dependencias indirectas.

## Lote 1 propuesto para revisi?n ? no retirado

Solo referencias **locales del repositorio Windows**, no worktrees, remotas, builds ni evidencias:

| Referencia local | SHA | Comprobaci?n |
|---|---|---|
| `e3/wave64-reduction-micro-20261124` | `ad9383df2c231990fc1504117efb70aff089872c` | Sin worktree asociado; igual a remoto consultado; 0 commits exclusivos frente a ese remoto. |
| `e3/windows-bank-aa-20261124` | `d990a1d82c4776c682f4239c12541182052fd273` | Sin worktree asociado; igual a remoto consultado; 0 commits exclusivos frente a ese remoto. |

No se encontr? el nombre de esas referencias en scripts, runtime o renderer, ni en argumentos de procesos WSL observados. Los informes hist?ricos s? las mencionan y sus commits y artefactos se conservan; no se demuestra ausencia de consumidores externos. Ninguna punta es ancestro de `master` o `origin/integration/me1`; `branch -d` podr?a rechazar ambas al no tener upstream configurado. Revisar y resolver este requisito sin `-D` antes de cualquier retirada.

Respaldo `out/backups/limpieza-20261124/e3-local-refs-lote1.bundle`, 650.476 bytes, SHA-256 `767094122dc76decb8634cb5706e548a92e8c7fed7cbc351fe71a7cbe62444ab`; `bundle verify` y `list-heads` PASS. Se ejecut? `bundle unbundle` en un directorio de objetos vac?o y se comprobaron commits y ?rboles sin usar objetos alternativos; evidencia en [lote1-bundle-verification.json](lote1-bundle-verification.json). La recuperaci?n futura es `git fetch <bundle> <ref>:<ref-local>`. Ninguna eliminaci?n se ha realizado.
