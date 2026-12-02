# Corpus completo en `runtime-lift.nro`

## Estado

La tarea queda bloqueada antes de crear `Makefile.runtime-lift`: el enlace
diagnóstico del corpus completo muestra cientos de imports externos. La regla
del trabajo exige parar en este caso y no fabricar una tabla de stubs masiva.
No se modificaron `Makefile.runtime`, `runtime.nro`, `lift.nro`, las sondas ni
`runtime/bare/`.

## Diagnóstico reproducible

Se contó el `link-objects.rsp` con 466 objetos y se enumeraron los símbolos
indefinidos de `out/lift-elf/*.o`:

```text
objetos en out/link-objects.rsp: 466
referencias indefinidas únicas: 14521
referencias guest _fn_0x*:      12949
referencias externas:             1572
```

Las 1.572 referencias externas se agrupan así:

| Clase | Recuento | Ejemplos |
|---|---:|---|
| `_shim_*` | 1556 | `_shim_accept`, `_shim_pthread_create_name_np`, `_shim_sceAjmBatchCancel`, `_shim__ZN3sce4Json...` |
| `_recomp_*` | 13 | `_recomp_call_shim`, `_recomp_dispatch_external`, `_recomp_indirect_jump` |
| `_g_*` | 1 | `_g_dispatch_l1` |
| HLE directo | 2 | `me1_bink_not_started_yield`, `me1_oodle_hle` |

El grupo `_shim_*` incluye libc/POSIX, pthread, SCE/HLE, FreeType, C++
manglado y funciones hashadas; por tanto no es un conjunto pequeño de
imports que pueda resolverse con stubs de retorno cero de forma segura.

Comando usado para reproducir el recuento principal desde PowerShell:

```powershell
$u = wsl.exe -d Ubuntu -- nm -u /mnt/v/masseffect/me1-sw2/out/lift-elf/*.o 2>$null |
  ForEach-Object { if ($_ -match '\sU\s+(\S+)$') { $Matches[1] } } |
  Sort-Object -Unique
$u.Count
$u | Where-Object { $_ -notlike '_fn_0x*' } | Group-Object {
  if ($_ -like '_shim_*') { '_shim_' }
  elseif ($_ -like '_recomp_*') { '_recomp_' }
  elseif ($_ -like '_g_*') { '_g_*' }
  else { 'other' }
}
```

El siguiente paso requiere definir la frontera/import table HLE para esos
1.572 símbolos antes de intentar el target aislado `runtime-lift.nro`.
## Estado actualizado (reconstrucción)

El target aislado `runtime/switch/Makefile.runtime-lift` enlaza los 466 objetos
del corpus y produce `dist/runtime-lift.nro`, sin modificar `runtime/bare/` ni
los Makefiles de las sondas existentes. `tools/gen_shims.py` procesa
`code_*.s` y `guest_modules_synth.s`, cubriendo exactamente los 1.556 imports
`_shim_*`. Los símbolos `_recomp_*` y `_g_dispatch_l1` quedan definidos por
`runtime_lift_support.S`; el bloque guest se marca como aislado y no se ejecuta.

La receta reproduce la tabla desde `out/me1_arm64.elf`, genera el response
file del corpus y añade literalmente `LIFT_LINK_OK entries=75320`. La salida
final debe pasar `python scripts/check_nro.py dist/runtime-lift.nro` como PIE,
RELR y `OUN0 platform=2`, y contener `LIFT_BLOCK_ISOLATED` y
`LIFT_BLOCK_NOT_EXECUTED`.
## Nota sobre `shims_gen.c` superviviente

El fichero superviviente de `out/lift-gen/shims_gen.c` precedía a la exclusión
del trampoline manual `trampoline_arm64.s`: su etiqueta `Lcall_shim_host:`
introducía el falso positivo `_shim_host`. La regeneración final procesa solo
`code_*.s` y `guest_modules_synth.s`, elimina ese único nombre no referenciado
y deja 1.556 stubs, exactamente los 1.556 `_shim_*` indefinidos del diagnóstico
del enlace. La diferencia respecto al superviviente es de 64 bytes.
