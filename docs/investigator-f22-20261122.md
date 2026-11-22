# Revision independiente del Investigador, 22-nov 17:58

Resumen recibido del orquestador a las 18:05; fuente: mensaje del Investigador, no archivo original.
Responsable implementacion E1; validacion posterior Investigador. Antes de otro candidato.

- P1: shader_package.h:164-177. La identidad primaria incluye direccion guest/runtime bruto.
  Agrupar por etapas, GCN y perfil; probar variantes con compatibilidad y deserializar
  reubicando a la direccion actual. Validar reubicacion y runtime incompatible.
- P2: separar codigo ausente, variante incompatible y contrato. Conservar la primera
  solicitud completa y acotada en RAM, sin depender de claves truncadas en el log.
- P3: traduccion de respaldo en uso normal; strict para diagnostico. Una cache negativa
  debe invalidarse al cambiar paquete/contrato y no ocultar variantes nuevas o mutaciones.
- M1: los 16 MiB de GuestTextureCache incluyen snapshot CPU e imagen GPU. Hacer presupuesto
  configurable, independiente de process_free, y medir varios tamanos: bytes subidos,
  aciertos, memoria y pixeles. Anadir totales CPU y pared por fase con WorkScope en RAM.
- L1, M2 y submits sin draws siguen pendientes explicitos. ComputeImageCache y el
  procesamiento de submits sin dibujos carecen aun de contrato general completo.

Evidencia: out/console/f22-read-20261122-171337/partial-after-close.bin.
20 jobs presentados de la ventana retenida promedian 83,1 ms; no es el total de todos los
jobs ni una cadencia sostenida del juego. Pipelines y compatibilidad estan acreditados
solo dentro de su alcance. El paquete contiene GCN ccd60656 en otra direccion/runtime;
no contiene 7b499611. Las claves de misses truncadas no reconstruyen la especializacion.
No atribuir codigo ausente, variante incompatible y fallo de contrato a una misma causa.

Avance posterior a la prioridad CPU: seleccion exacta y solicitudes ME1REQ03 en
`docs/shader-contract-review-20261122.md`. Controles locales PC/AArch64 ejecutados;
0498 y la validacion de 995 siguen abiertos. No es un cierre de P1/P2/P3 ni M1.
