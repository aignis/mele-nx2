# T2879: contrato de auditoría para la PoC #847

Dependencia: T2874/a91f1dd1; no modifica el emisor.

Ejecutar guard.py baseline --inventory INVENTARIO --out POLICY en WSL. Congela
hashes de los 466 objetos ARM64 y ocho del puente, secciones ejecutables y
funciones ELF con tamaño >=32. No compara solo nombres. guard.py inspect
--policy POLICY --contract CONTRATO --out RECIBO INPUTS inspecciona todos los
miembros, incluso no extraídos, de cada .a. CONTRATO contiene forbidden_symbols.
Se rechazan objetos idénticos, código idéntico con símbolos renombrados y símbolos
prohibidos tanto definidos como referenciados. Los ar GNU/BSD se leen sin extraer;
se preservan ordinales para miembros duplicados. Thin archives, bitcode/LTO y
objetos opacos se rechazan. Colisiones conservadoras requieren revisión, nunca
whitelist automática. El corpus viejo también es AArch64: e_machine no distingue
backend ARM64 de C++ compilado a ARM64.

El auditor ampliado scripts/t2879/audit.py (sustituye la invocaci?n T2874) exige fallback_audit en PLAN:
baseline_policy, baseline_policy_sha256, semantic_report,
semantic_report_sha256, generation_receipt, generation_receipt_sha256,
runtime_witness, emitted_files, expected_operations, expected_targets.
La política debe corresponder al inventario completo, sin quitar objetos viejos.
El reporte semántico debe tener policy=fail-explicit-no-arm64-fallback,
fallback_count=0, delegated_count=0, operations (id→cpp/explicit_failure),
targets (id→resolved/explicit_failure), emitted_sha256 (ruta→SHA256),
explicit_failure_handler y runtime_witness_sha256. Los conjuntos esperados deben
proceder del frontend ELF/CFG y decodificación independientes, no inferirse de
lo que el emisor consiguió emitir. No aceptar reporte escrito a mano como prueba.
El recibo del generador y el witness quedan vinculados por hash; la revisión
posterior debe comprobar su producción y que ejecuta handlers reales, destinos
indirectos desconocidos y opcode no implementado, con fallo explícito observable.

La integración revisa .o/.a seleccionados, recibos, miembros de todos los archivos,
símbolos y fingerprints del ELF final, y registra los miembros mencionados en
mapa. Una mención en mapa no acredita ejecución ni retención de cada sección.
Las bibliotecas implícitas del toolchain y sus miembros necesitan además revisión
del trace de enlace al componer el candidato; no se certifica su procedencia aquí.
La ausencia de llamadas externas no acredita ausencia de fallback: un selector
inline, código modificado o reimplementado puede evadir fingerprints y símbolos.
Por eso el estado es STATIC_AUDIT_PASS_SEMANTIC_ACCEPTANCE_PENDING y nunca PASS
semántico global. Exigir revisión de fuentes/emisión y witness funcional antes de
aceptar candidato. HLE y video_core actuales se conservan según #847; solo se
prohíben rutas al corpus/puente sustituido, no todo servicio HLE.

Prueba reproducible: wsl -d Ubuntu -- python3 RUTA/scripts/t2879/test_guard.py.
Usa compiladores reales (g++, ar, objcopy, nm y GCC AArch64 devkitPro), sin NRO.
Positivos: objeto C++ y archivo puro; negativos: objeto ARM64 directo y archivado,
código antiguo renombrado, puente definido sin llamada externa, archivo mixto,
miembro puente no extraído (ausente del ELF), reporte con fallback/delegación y
destino no clasificado. Se vuelve a ejecutar test_pipeline.py de T2874.

Inventario real conservado en out/t2879: política de 474 objetos/493 fingerprints;
4+408+187+1 miembros inspeccionados en los cuatro archivos efectivos. El mapa
menciona 4+5+187+1; nm del ELF control tiene 1154234 símbolos definidos.
Son evidencia de control, no certificación del candidato todavía inexistente.
