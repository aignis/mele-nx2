# P-C9 — simbolización de excepciones ARM64 (Codex)

Estado: implementado y validado con fixture enlazado AArch64 y ELF real. Herramienta de solo lectura; no modifica el runtime, sus logs o el corpus de DeepSeek.

## Uso

Desde `me1-sw2`, usar **el ELF exacto de la ejecución que falló**:

```powershell
python tools/symbolize_arm64.py out/me1_arm64.elf --elr 0x44b58af4 --esr 0x96000061 --far 0x4bce7378
# Varias direcciones (por ejemplo ELR y LR):
python tools/symbolize_arm64.py out/me1_arm64.elf --elr 0x44b58af4 0x40000000
```

Las direcciones anteriores son de un build observado, no constantes reutilizables tras reconstruir. Para calcular FAR relativo al huésped, añadir `--guest-base BASE --guest-size SIZE`, usando valores medidos en esa misma ejecución. No deducir base a partir de otro build.

Salida JSON: función `_fn_0x...`, dirección/offset ARM64, etiqueta de bloque huésped más cercana dentro de esa función y desplazamiento ARM64 desde la etiqueta. También incluye decodificación de ESR para Data Abort/Instruction Abort, dirección de escritura, validez de FAR y código de alineación cuando corresponde. Las direcciones fuera de una función huésped quedan `unmapped`, incluidos helpers host.

**Precisión:** una etiqueta `L_fn_..._loc_...` identifica un bloque. Su desplazamiento ARM64 no es un desplazamiento x86. La herramienta no afirma conocer la instrucción x86 exacta; para el opcode ARM64 se puede usar:

```powershell
& 'C:/Program Files/LLVM/bin/llvm-objdump.exe' -d --start-address=0x44b58af4 --stop-address=0x44b58af8 out/me1_arm64.elf
```

El parser requiere ELF64 little-endian ET_EXEC/AArch64 con tabla estática de símbolos. Valida límites de tablas; un ELF stripped o malformado da error. El hash SHA-256 de las tablas de símbolos/nombres permite distinguir la información usada; no es un hash del ELF completo. Las tablas se capturan en memoria y luego se procesan sin invocar nm ni cargar librerías del juego.

## Verificación

`python tests/test_symbolize_arm64.py`: tres tests PASS. El fixture compilado con clang/lld contiene dos funciones huésped, dos bloques y un helper host intercalado: se verifican comienzos, offsets dentro de bloque, exclusión del helper y direcciones fuera de código. También se rechazan cabeceras malformadas y se comprueban los bits ESR/FnV.

En el ELF real de unos 326 MB y 4.018.689 símbolos, el ejemplo observado resolvió ELR `0x44b58af4` como `_fn_0x1488830+0x11c`, bloque `0x1488830` + offset ARM64 `0x118`. `llvm-objdump` confirmó `str q0,[x28,x16]` en esa dirección. ESR `0x96000061`: Data Abort, escritura, DFSC=0x21 (alineación).

`out/codex-symbolizer/example.json` conserva una salida de ejemplo. Su cálculo FAR usa una base de demostración suministrada en CLI, no una medición del runtime; no usar ese offset como evidencia del fallo original. Para diagnósticos nuevos deben capturarse ELR/ESR/FAR/base y conservar el ELF correspondiente antes de reconstruir.

Siguiente para DeepSeek: usar el comando al encontrar la próxima excepción después de MMU, junto al ELF que produjo la traza. Esta herramienta no detecta por sí sola esperas, deadlocks ni corrección semántica del código levantado.
