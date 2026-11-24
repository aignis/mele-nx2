# Inventario antes y despues - 24-11-2026 10:30 CET

Se retiraron exactamente dos ramas locales autorizadas; no se retiro ningun worktree, rama remota, archivo, corpus ni evidencia. Otros elementos requieren comprobacion de dependencias, cambios exclusivos y bundle antes de cualquier retirada.

## Lote 1: referencias locales retiradas

| Referencia | SHA | Resultado |
|---|---|---|
| `e3/wave64-reduction-micro-20261124` | `ad9383df2c231990fc1504117efb70aff089872c` | Local retirada; remoto y evidencia conservados. |
| `e3/windows-bank-aa-20261124` | `d990a1d82c4776c682f4239c12541182052fd273` | Local retirada; remoto y evidencia conservados. |

Antes de ejecutar `git branch -D`, expresamente autorizado para estas dos ramas, se verifico que ambas puntas coincidieran con remoto y bundle y no estuvieran asociadas a worktrees. Sin coincidencias de sus nombres en scripts, runtime o renderer ni argumentos de procesos WSL observados. Los informes historicos las mencionan; sus commits, remotas y artefactos se conservan. Despues se comprobo la ausencia de las dos refs locales y la presencia de las refs de seguimiento remotas.

Bundle `out/backups/limpieza-20261124/e3-local-refs-lote1.bundle`: 650.476 bytes, SHA-256 `767094122dc76decb8634cb5706e548a92e8c7fed7cbc351fe71a7cbe62444ab`; `git bundle verify` y `list-heads` PASS. Se hizo `bundle unbundle` en un directorio de objetos vacio sin alternativos y se verificaron 297 objetos alcanzables, ninguno ausente: [evidencia](lote1-bundle-verification.json). Para recuperar: `git fetch <bundle> <ref>:<ref-local>`. Ninguna rama remota se propone para borrar.

## Inventarios y elementos conservados

- [E1](inventario-e1.md), `ee221f93`, SHA-256 `e823e0f84e56ecd7226afaca6cc7bb4ea2e21e222b1880a6cb776bdd476578ba`; ancestro de `origin/e1/t8-native-wake-opt` observado en `171db185`. Conservar A/B, corpus, fuentes comunes y evidencia.
- [E3](inventario-e3.md), `2d119096`, SHA-256 `fdbcf0f98b23cf1404230b21f03a22beca5f7d099c50064523c272c39bfbf544`; ancestro de `origin/e3/windows-d09-fallback-20261124` observado en `3463f295`. Conservar bancos, capturas, builds y upstream modificado. Las rutas literales comprobadas son 8/8 E1 y 91/91 E3; ver [detalle](rutas-e1-e3.json).
- [E4](inventario-e4.md), `d9c01726`; relevo `3fea9bca` identifica `/home/icasula/e4-buffer-gc-base` (`ee2c3a28`), `/home/icasula/e4-base-build2` y `/home/icasula/e4-gc-build2`. Conservar esos recursos, la biblioteca #5047 aceptada y el arnes GC. E4 declara que no creo ni modifico los diez cambios de raiz.
- [Worktrees Windows](windows-worktrees-status.json): 86 rutas registradas; los cuatro Relevo son de gestion exclusiva de la app. `me1-sw2-f2c060` existe pero su metadato Git falla; no tratar la etiqueta prunable de WSL como autorizacion de borrado.
- [Inventario ext4](inventario-ext4.json): 199 rutas directas y repositorios hasta un nivel adicional; propietarios inferidos por prefijo no estan confirmados. Todos conservados. [Procesos observados](processes.txt) y ficheros de refs, stashes, ignorados y estado se conservan junto a este informe.
- Raiz compartida: los diez cambios anteriores se conservan sin atribucion inferida. E1 verifico `out/cleanup-root-backup-20261124-102045` (#546); originales intactos.
- `integration/me1` local Windows `81575e604c40558178c1f7ef52dd61b8a2e51861`; `origin/integration/me1` `1227c8e790a847cee439e9d31a9dfeacd9105892`; 07 remoto `bbceac06162b74d53a2adcdde35a024abaef86ed`; 08 local `c4e3bc2c80dd90fa82fe462cac30b766a4153a52`. No se movio integracion.

## Puerta 08 y seguimiento

PID QEMU 53418 terminado, no repetido. Log `/home/icasula/e2-08-formal-20261124/formal-run/gate/0/qemu.log`, SHA-256 `2c0994a09a711670fb4b472f7a643f10966313ba32fddd606082951af617bcb0`; [resultado](qemu-08-result.json). IME a 480,759861 s, 3.186 submits/presents, 0 violaciones y errores, sin contaminacion; codigo 124 al detener en IME. No valida GPU real.

Incidencia: se creo el worktree `/home/icasula/e2-cleanup-inventory` antes de leer el texto completo de #545 que prohibe abrir worktrees durante inventario; se conserva y no se abrieron mas. E4 se dedica exclusivamente a FTP con Switch y verificacion (#547). No se amplia el lote sin nuevas pruebas y autorizacion.
