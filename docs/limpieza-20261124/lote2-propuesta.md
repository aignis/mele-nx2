# Lote 2: examen preliminar, sin autorizacion de retirada

No se ha retirado ningun worktree ni rama. Ninguno se declara inequivocamente elegible hasta comprobar referencias mas profundas, procesos y manejadores Windows; las comprobaciones siguientes son una fotografia acotada, no prueban ausencia total de dependencias.

| Ruta | Rama | HEAD | Contenido no versionado/ignorado |
|---|---|---|---|
| `/home/icasula/e2-audio-float-headroom` | `e2/t8-audio-float-headroom` | `50cb9f168b5cb320cf14501e4be9443cbbbe356c` | Ninguno segun status --ignored; sin submodulos. |
| `/home/icasula/e2-gcn-windows-recipe` | `e2/t8-gcn-windows-recipe` | `837fcbf3b3114904aa6152c182951ec9c58434b9` | Ninguno segun status --ignored; sin submodulos. |
| `/home/icasula/e2-f952-bink-source` | `e2/f952-bink-d00-export` | `e1c18eb3cdcaba46152ad96cb096290d6030f5ba` | Ninguno segun status --ignored; sin submodulos. |

Cada HEAD coincide con el remoto consultado y no tiene commits exclusivos frente a su rama remota. No se detectaron procesos WSL con cwd, ejecutable, argumentos o descriptores bajo esas rutas, ni enlaces hacia ellas en `/home/icasula` hasta profundidad dos. La busqueda en scripts/docs/runtime/renderer de los repositorios activos inspeccionados hallo solo menciones de inventario. No se han comprobado todos los manejadores Windows, enlaces mas profundos ni todas las referencias de artefactos externos. Revalidar estado, remoto, procesos y dependencias al momento de una eventual retirada. Ver [datos](lote2-candidatos.json).

Respaldo `out/backups/limpieza-20261124/e2-worktrees-lote2.bundle`, 9.453.725 bytes, SHA-256 `88649538761a659b4b4308141534f6cbc80c086655504e47e4474303db960d47`; `git bundle verify` y `list-heads` PASS. Recuperacion en almacen de objetos aislado: 4.181 objetos alcanzables y 0 ausentes, [evidencia](lote2-bundle-verification.json). Para recuperar refs: `git fetch <bundle> <ref>:<ref-local>`. El repositorio Git comun `/home/icasula/e1-spin-fastpath/src/.git` esta expresamente excluido.

Retenidos: `/home/icasula/e2-cache-plus-dirty` aporta la biblioteca aceptada; `/home/icasula/e2-integration-07-hud-audio` y `e2-integration-08-force-general` contienen builds/ELF y archivos no versionados de candidatos; `/home/icasula/e2-host-silent-audio` y `e2-icache-integration` contienen builds o NRO ignorados. No se proponen worktrees Relevo, builds, bancos ni evidencias.
