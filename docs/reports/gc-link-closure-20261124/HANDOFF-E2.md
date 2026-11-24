# Corte urgente: punto 3 transferido a E2

Punto 2 independiente publicado: 02cb824069019e112eeb34f2a28d73f02d9c7fda,
origin/e1/unique-buffer-fatal-close. Inyecciones VMA y BDA separadas PASS;
ver ../buffer-fatal-stop-20261124/README.md y sus límites de componente.

Punto 3: este snapshot de e1/gc-bank-link-closure se conserva para E2, no se integra.
El banco está terminado y no hay jobs propios activos. No es preciso recompilar
para revisar las evidencias. E2 queda dueño de la aceptación y de cualquier cambio.

Banco: /home/icasula/e1-gc-link-closed-final-20261124
ELF: native/t8-gc-g3-unique-buffer
Mapa: g3-link.map
Resultado de procedencia/mapa/ELF: closed-link-results.json (PASS)
Resultado GPU real G3/SlotVector/VMA: gpu-bank-results.json (PASS, cero VUID nuevos)
Último log del verificador: /home/icasula/e1-gc-link-verify-final.log
Hashes y rutas completas: artifact-manifest.json de esta carpeta.

Se reconstruyeron 221 objetos; se contrastaron 2041 entradas efectivas, 31 headers,
1990 fuentes y 298 registros de símbolos/aliases críticos. Los cuatro tests incluyen
los negativos de objeto desconocido/miembro ambiguo. El banco se terminó por etapas
sobre el mismo ELF tras endurecer los verificadores de metadatos; las recetas
iniciales están en recipe-sources y recipe-hashes.json. La receta entregada añade
los guardas/finalizadores para una ejecución futura completa, no reejecutada aquí.

Evidencia host y comandos están preparados; no certifican un ELF Switch ni otro
banco anterior de E3. README.md detalla las fronteras FFmpeg/toolchain, reconstruidos
frente a reusados y las comprobaciones que E2 debe hacer en la composición Switch.
El simulador PC no se ha iniciado y esperará el esquema de E3.
