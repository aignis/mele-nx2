# B1: auditoría del corpus real, 24-11-2026

Corrección posterior: el filtro de base de esta entrega omitía la forma impresa
`[RBP-...]`. El inventario y la reensamblación siguen siendo válidos, pero las
cifras 734/2.119 NO cierran B1. El análisis corregido y el pase productizado están
en [b1-tso-rbp-fix-20261124](../b1-tso-rbp-fix-20261124/README.md): 928 accesos
estructurales y 8.486 conservadores, con ambos signos del desplazamiento. Las
clasificaciones y datos históricos siguientes se conservan como evidencia.

Resultado estático con el criterio B1 «frame MOV RBP,RSP sin otra reasignación»:
**734 accesos ARM sin orden (642 GPR + 92 vectoriales), 689 instrucciones guest,
115 funciones, 50 bloques**. No son 734 funciones ni una medición de carreras ejecutadas.
Los 466 objetos originales, su RSP, integration/me1 y NRO 09 permanecen intactos.
Rama documental e1/b1-real-corpus-audit desde
[591a7b98](https://github.com/aignis/mele-nx2/commit/591a7b98557239edf5750434064839a91651f36d).

## Inventario verificado

| Objetos elegidos por switch-corpus.rsp | Fuentes reales correspondientes |
| --- | --- |
| 174 t1-generic-spin-v3-20261123 | .s del mismo directorio |
| 291 jump-table-recovery/corpus-evaluation/on/objects | 62 .s allí + 229 .s de pfof-pc-evaluation/corpus-evaluation/on/objects |
| 1 code_006 parcheado | t1-generic-spin-switch-corpus-20261123/code_006.s |

Son 465 code_*.o + guest_modules_synth.o; este último no tiene accesos RBP.
75.320 símbolos _fn únicos por unidad: 70.119 funciones guest y 5.201 stubs sintéticos.
No contar .globl y etiqueta como dos funciones. Copia ext4: 1.247.587.983 B de fuentes,
370.454.560 B de objetos. Los 466 SHA-256 coinciden con el manifiesto sellado; los
229 objetos heredados coinciden byte a byte con el baseline PFOF identificado.
Además, **reensamblados los 466** con clang-19 / cortex-a78c+crypto: PASS 466/466 en
secciones PROGBITS (incluida .text y CPUABI) y relocaciones canónicas símbolo/tipo/offset/addend.
Esto vincula las fuentes examinadas con los objetos reales, sin sustituirlos por out/lift-elf.

## Recuento y límite de la prueba

Se prefiltran funciones con operandos [RBP/EBP...] y se inspeccionan escrituras a
RBP/EBP/BP/BPB; MOV RBP,RSP establece frame, POP RBP/LEAVE son restauraciones.
Prefijos VEX/LOCK se normalizan; 50 destinos RBP prefijados comprobados, sin cambiar el total.
Se cuentan instrucciones ARM guest [x28,xN], excluyendo accesos ya protegidos por DMB
adyacente; LEA, accesos a la pila host y cálculos de direcciones no son cargas/stores.
Una instrucción guest RMW puede producir dos sitios ARM.

| Clase estructural, RBP/EBP como base | Funciones | Sitios guest | Sitios ARM sin orden |
| --- | ---: | ---: | ---: |
| Sin frame puro y con otras escrituras de RBP | 93 | 572 | 616 (524 GPR + 92 vector) |
| Sin establecimiento local de frame, RBP heredado | 21 | 116 | 116 GPR |
| Frame establecido, después reasignado | 1 | 1 | 2 GPR |
| Total | 115 | 689 | 734 |

Si se incluye RBP como **índice**, no solo como base [RBP+x], el conjunto es
1.062 accesos ARM (731 GPR + 331 vector), 957 sitios guest, 139 funciones, 55 bloques.
No mezclar estas dos definiciones al comparar auditores.

Hallazgo adicional: la prueba de frame por firma no demuestra dominancia. El modo
`--cfg` sigue saltos b/b.cond/cbz/cbnz/tbz/tbnz emitidos y estados antes/después de
MOV/POP/LEAVE; encuentra **1.385 accesos base adicionales sin frame demostrado**.
La unión conservadora es 2.119 accesos (2.016 GPR + 103 vector), 2.062 sitios guest,
165 funciones, 86 bloques. Parte procede de guardas de saltos indirectos que permiten
entrar en bloques interiores: es una sobreaproximación estática, NO 1.385 defectos
alcanzables demostrados. Ejemplo: code_018, _fn_0x1064d0, JMP RSI puede resolver a
0x1064fb y llegar a [RBP+8*R8-0x30] saltándose MOV RBP,RSP.
Los números estructurales y conservadores se guardan separados, con PC y línea de fuente.

## Punto mínimo de cambio y receta ejecutable

PS4Recomp Go está disponible: C:/src/PS4Recomp y la copia histórica
out/jump-table-recovery/lifter (copiados a ext4/emitter). En ambas versiones:
`pkg/lifter/arm64_lifter_tso.go:tsoApplies` (~222-239) excluye RBP/EBP sin consultar
la función; `applyTSO` (~257) solo reescribe escalares. El contexto `fn` está disponible
en `arm64_lifter.go:LiftInstructionToBuf` (~813 actual / ~823 recovery).
Cambiar solo el case RBP ordenaría también frames privados; retirar solo esa exclusión
NO cubriría vectoriales, excluidos antes. La solución Go exige prueba de frame por función/
sitio y fallback con barreras para los vectoriales RBP seleccionados. El Go actual y la
copia recovery tienen hashes distintos; no regenerar todo con el actual sin controlar
liveness/JT/ABI/spin. No se ha modificado ni compilado PS4Recomp en esta tarea.

Para este corpus, menor delta: un pase opt-in, por función/PC y con hashes obligatorios,
antes del rewrite actual de tools/rewrite_acquire_release.py. Ese script hoy solo cambia
LDAPR/STLR existentes: ejecutarlo tal cual NO corrige los LDR/STR omitidos por RBP.
Reutilizar su política de fallback: DMB ISHLD después de carga, DMB ISH antes de store;
vale también para vectoriales, no requiere scratch, no altera NZCV ni registros.
`trial.py` ejecuta esa receta exclusivamente sobre copias ext4, reaudita y ensambla solo
los bloques seleccionados; genera replacement.rsp nuevo sin instalarlo ni enlazarlo.

```
cd /home/icasula/e1-console-crash/docs/reports/b1-real-corpus-20261124
python3 check_audit.py
python3 stage.py /mnt/v/masseffect/me1-sw2 /home/icasula/b1-NEW
python3 audit.py /home/icasula/b1-NEW/sources /home/icasula/b1-NEW/audit.json
python3 reassemble.py /home/icasula/b1-NEW /home/icasula/b1-NEW/reassembled
python3 trial.py /home/icasula/b1-NEW /home/icasula/b1-trial-NEW
# Variante conservadora para no promover una suposición de frame no probada:
python3 audit.py /home/icasula/b1-NEW/sources /home/icasula/b1-NEW/audit-cfg.json --cfg
python3 trial.py /home/icasula/b1-NEW /home/icasula/b1-cfg-trial-NEW /home/icasula/b1-NEW/audit-cfg.json
```

## Coste medido en ext4 y siguiente puerta

Auditor estructural: 28,84 s; con CFG: 58,02 s. Reensamblado completo y comparación:
154,09 s, cuatro workers. Prueba mínima: parchear/reauditar 50 bloques 7,55 s,
ensamblarlos 21,46 s, 734 barreras, +2.936 B en .text, cero sitios base pendientes
según el criterio estructural. Prueba conservadora: 86 bloques / 240.430.272 B fuente,
parchear/reauditar 19,06 s, ensamblar 35,93 s, 2.119 barreras, +8.476 B .text,
cero sitios base pendientes según CFG conservador. Son tiempos de preparación host,
con parte del reensamblado completo concurrente; NO coste de ejecución ni FPS.
Se recomiendan los 86 bloques si se exige no confiar en el frame no demostrado.

Pendiente para promover: revisión del pase, cierre del auditor sobre el corpus nuevo,
ISA/check de enlace y litmus MP en hardware ARM. No se ha enlazado ni ejecutado el juego,
QEMU ni NRO. La receta no afirma TSO completo para vectores no-RBP/cadenas ni cambia
atomicidad o tearing. Evidencia completa ext4: /home/icasula/e1-b1-real-corpus-20261124;
inventario, sitios, hashes, comandos/resultados y seis fixtures PASS acompañan el informe.
