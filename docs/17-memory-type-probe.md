# P-C7 — acceso SIMD desalineado y atributos de memoria (Codex)

Prueba independiente, sin juego ni cambios al runtime de DeepSeek. Ejecutar desde `me1-sw2`:

```powershell
./scripts/test-memory-type.ps1
```

Los tres programas usan el mismo fuente `tests/arm64/indirect/memory_type.S`, QEMU virt/cpu max y SCTLR_EL1.A=0. La variante MMU habilitada configura una tabla de primer nivel con bloques de 1 GiB, identidad para código/RAM como Normal WB y UART como Device-nGnRnE. Una segunda dirección virtual mapea los mismos bytes físicos de RAM como Device. Se prueba STR Q/LDR Q a un offset de ocho bytes respecto a una base alineada a 16; en el caso positivo también a un offset de un byte.

Resultado estable: `out/codex-memory/runs/run-m88g3mhr/verification.json`.

| Modo | Resultado observado | Aceptación |
|---|---|---|
| MMU apagada, A=0 | Data Abort, EC=0x25, WnR=1, DFSC=0x21 | Control negativo PASS, exit 1 |
| MMU encendida, RAM Normal | Stores/loads desalineados coinciden en contenido | PASS, exit 0 |
| MMU encendida, alias Device de la misma RAM | Data Abort, EC=0x25, WnR=1, DFSC=0x21 | Control negativo PASS, exit 1 |

Los vectores de excepción verifican la clase, dirección de acceso de escritura y código de alineación; un timeout o una excepción distinta no cuentan como aceptación. El runner conserva ELF, fuente/hash y logs por ejecución y publica el último informe atómicamente. Enlace freestanding estricto, sin red ni monitor QEMU.

Esta prueba discrimina el tipo de memoria como causa suficiente en este entorno. No demuestra una limitación general de ARM64 ni valida consola. No justifica convertir todos los accesos Q a accesos de ocho bytes: un acceso de ocho también puede quedar desalineado para Device. La integración debe establecer atributos correctos para RAM y mantener Device para MMIO.

DeepSeek ha recibido la indicación por UI, ha reproducido por su cuenta el éxito con MMU/Normal y comunica que adopta esa solución, dejando el troceado SIMD desactivado por defecto. Codex aporta el control adicional con alias Device y la evidencia repetible; el runtime y su reconstrucción siguen a cargo de DeepSeek.
