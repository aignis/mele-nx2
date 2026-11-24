# Diff mínimo equivalente en PS4Recomp Go (documentación, no aplicado)

Fuentes disponibles y hashes fijados en el informe anterior: copia histórica ext4
`/home/icasula/e1-b1-real-corpus-20261124/emitter/recovery` y checkout
`C:/src/PS4Recomp`. Ningún repositorio externo se ha modificado. Este documento
especifica el diff y los contratos de sus helpers; no es un parche Go compilado.
El producto validado de esta entrega es el posprocesador Python.

En `pkg/lifter/arm64_lifter.go:LiftInstructionToBuf` (recovery ~823, actual ~813):

```diff
- lines = l.applyTSO(inst, lines, start)
+ lines = l.applyTSO(inst, lines, start, fn)
```

En `pkg/lifter/arm64_lifter_tso.go` (~257):

```diff
- func (l *Arm64Lifter) applyTSO(inst disasm.Instruction, lines []string, start int) []string {
+ func (l *Arm64Lifter) applyTSO(inst disasm.Instruction, lines []string, start int, fn *disasm.Function) []string {
+     if rbpBase(inst.Inst) && !l.rbpFrameProven(fn, inst.Address) {
+         return fenceRBPBody(lines, start)
+     }
      if !tsoApplies(inst.Inst) {
          return lines
      }
```

Los helpers nuevos deben cumplir exactamente estos contratos:

- `rbpBase`: operando explícito Mem.Base == RBP o EBP. No incluye RBP solo como
  índice, pila implícita RSP ni LEA sin acceso de memoria.
- `rbpFrameProven`: caché por función/PC, inicialmente no-frame en entrada; frame
  después de MOV RBP,RSP; POP RBP/LEAVE lo retiran. Cualquier otra escritura de
  RBP/EBP/BP/BPB (incluidos prefijos, destinos XCHG y VEX) invalida la exclusión
  para toda esa función, igual que el pase validado. En la unión de caminos se
  exige {frame}, no «algún camino frame»; desconocido/no alcanzado es no probado.
- Las aristas deben representar las que emite el backend, incluidos los guardas
  de JMP indirecto: `arm64_lifter.go` ~1270 usa fn.JumpTables[PC] cuando existe,
  y ~1277 cae a fn.BlockOrder. Usar solamente sucesores directos o solamente
  JumpTables omitiría los bypass de prólogo que amplían 928 a 8.486 accesos.
- `fenceRBPBody`: conserva lines[:start] y todas las instrucciones/texto; inserta
  DMB ISHLD después de carga guest [x28,xN] y DMB ISH antes de store, salvo acceso
  ya protegido. Incluye GPR y vectoriales, con las mismas formas que el pase
  Python; no añade registros scratch ni cambia NZCV. No toca LDAPR/STLR/LSE.
- La caché debe ser privada de cada clon del lifter, no un mapa mutable compartido
  entre workers. nil fn y cualquier duda de análisis se tratan como no probado.

El nuevo caso debe ir ANTES de tsoApplies: esa función excluye SIMD/MMX antes de
examinar la base, y parseScalarAccess solo acepta GPR. Quitar RBP del switch de
exclusión ordenaría frames privados y aún dejaría fuera 2.113 accesos vectoriales
conservadores. Forzar orderedAccess sin scratch tampoco cubre vectoriales si se
mantiene ese parser. La equivalencia exige el pase de barreras general anterior.

Antes de aceptar una versión Go, comparar PC/función/operación contra las 8.486
selecciones congeladas, demostrar 247 objetos intactos y reauditar. Regenerar el
corpus con otro Go/lifter puede cambiar JT/liveness/ABI/spin fuera de B1; no forma
parte de esta entrega ni es necesario para usar el posprocesador.

Mem.Base debe examinarse como registro decodificado, sin depender del signo ni
del formato impreso del desplazamiento: [RBP-...] también pertenece a B1.
