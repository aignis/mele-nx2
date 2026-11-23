# Diagn?stico VMA fast clear

Binario cdd20395f79e2f2ce6afa81cc71e05b75e8ec421fed0b22ab892ff51853daf6c, salida 0. Proceso separado sin MapMemory y sin evaluar cierre (_Exit). Logs locales vma-diagnostic.stdout.log y vma-diagnostic.stderr.log; resultados en evidence-mapping.json.

GetUsableRegions tras construir MemoryManager y tras construir Rasterizer: [0x03730000,0x7ffe0000) y [0x7fff0000,0x10000000000). La ventana [0x7fd50000,0x80550000) y el RT no tienen cobertura continua; CMASK s?. VirtualQuery antes de MemoryManager muestra p?ginas comprometidas en 0x7ffe0000 y 0x7ffe8000, rodeadas de huecos libres. No se identific? su propietario ni se liber? reserva alguna. La reserva despu?s de construir MemoryManager coincide con las regiones utilizables; MEM_RESERVE por s? solo no demuestra conflicto indebido.

Este proceso explica el rechazo de validaci?n de VMA en la configuraci?n observada; no acredita que todos los procesos tengan id?ntica disposici?n ni que el cierre sea correcto. No se agrup? ni mape? el RT, no se comprob? alias o Protect y no se ejecut? P0. El acceso al mapa privado de VMA no se instrument?: no se afirma que una VMA sea libre bas?ndose solo en GetUsableRegions.
