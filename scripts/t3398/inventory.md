# T3398 — pareja guest que faltaba en N1.3

Ampliación de `scripts/t3395/inventory.md` (commit 7c4e188a), independiente del runtime. Se acredita la pareja estática, no la seguridad completa bajo hilos nativos ni el cierre del hito #127. No modifica corpus/NRO. La etiqueta «anillo de dibujado» del inventario anterior queda corregida: esta pareja mueve punteros de objetos en un recorrido de referencias; no se ha demostrado una relación con Submit/CP ni con el hilo dibujador.

Reproducir: `python scripts/t3398/audit.py --root V:/masseffect/me1-sw2 --elf C:/src/games/me1/eboot.bin`. Genera `out/t3398/proof.json` con fuentes/objetos, vtable, instrucciones, aristas CFG y comprobaciones. Se verifican code_135/code_151 contra recibos T2354, objetos seleccionados T3264 y LOAD del mapa final Thor T2592. La vtable se lee del segmento Orbis PT_SCE_RELRO del ELF original y se compara con el mismo rango del guest_image.bin usado por el banco. No depende de nombres supuestos del motor.

## Identidad de B y alias interprocedimental

Sea S el RSP guest estable de `_fn_0x791000` después de su prólogo (AND RSP,-32; SUB RSP,0xe0). No confundirlo con SP anfitrión. La función construye cuatro objetos B de 0x80 bytes y cuatro trabajos W de 0x20 bytes, en asignaciones distintas.

| i | B guardado en | W guardado en | Asignación que une W y B |
|---|---|---|---|
| 0 | `[S+0x40]`, PC79129a | `[S+0x38]`, PC7912f1 | PC7912ed: `[W+0x18]=RBX=B0` |
| 1 | `[S+0x50]`, PC791429 | `[S+0x48]`, PC791480 | PC79147c: `[W+0x18]=RBX=B1` |
| 2 | `[S+0x60]`, PC7915b8 | `[S+0x58]`, PC79160f | PC79160b: `[W+0x18]=RBX=B2` |
| 3 | `[S+0x70]`, PC791747 | `[S+0x68]`, PC79179e | PC79179a: `[W+0x18]=RBX=B3` |

Para i=0, 791199 devuelve B; 7911ac conserva B en RBX y los stores hasta 79129a usan ese mismo RBX. 7912d1 devuelve W sin cambiar RBX; 7912d4 carga la vtable 0x2235288 y 7912ea la instala. La vtable contiene `[0x6a2360,0x6a2370,0x6a23d0,0x6a2860]`: slot+0x10 es `_fn_0x6a23d0`. Las otras tres construcciones repiten esas asignaciones. Los trabajos se entregan al pool desde 7920a0…7920d6 y, en rondas posteriores, 792542…79254e. Esto identifica el objeto del trabajo; no acredita el orden de memoria interno del pool.

En `_fn_0x6a23d0(W)`, 6a23f3 lee RCX=`[W+0x18]` y 6a2400 lo conserva en `[RBP-0x48]`. Los caminos de recorrido llaman a `_fn_0x6a2870` en 6a24ad, 6a2677, 6a26c3 y 6a270f; cargan RDI desde ese slot antes de cada llamada. 6a288e del callee conserva RDI en R15: Bproductor=`[W+0x18]`. RSI apunta al campo que contiene el puntero de objeto candidato; 6a287b lee ese puntero en RBX. No es el B de otro uso cercano de R15.

En `_fn_0x791000`, el bucle comienza con i=0 en 7920f9. 792115…792124 calcula RCX=16*i y RAX=`[S+0x40+16*i]`. Por la tabla anterior, Bconsumidor=Bi=`[Wi+0x18]`=Bproductor. R12 se fija a `S+0x38+16*i` en 792152; los bloques 79221f,79229e,79238e recuperan B mediante `[R12+8]`, exactamente el mismo slot. No hay un supuesto de igualdad por offsets: las dos rutas proceden del mismo resultado de asignación y del store explícito W+0x18.

## CFG y protocolo del payload

En cada B: +0x40 es inicio del buffer, +0x48 fin exclusivo, +0x50 cursor publicado por productor, +0x60 cursor del consumidor, +0x68 unidad de alineación, +0x70 evento opcional, +0x78 contador con LOCK. Constructor de B0: 791203 asigna buffer de 0x1000 bytes, 791206 calcula fin, 79120d/791211 guardan límites, 791215 fija unidad=4, 79121c/791224 inicializan ambos cursores al inicio. El paso calculado `(-unit)&(unit+7)` vale8 con unit=4: se transporta un puntero guest u64 por slot.

Productor `_fn_0x6a2870`: toma RBX=`*RSI`, aplica filtros de nulidad/banderas/rango y puede añadir el objeto a la lista local B+0x10 si coincide su partición B+8. Solo la otra rama, desde 6a294e, usa este anillo. Incrementa `[B+0x78]` con LOCK; calcula R14=slot de escritura (reinicia al inicio cuando +0x50 llega al fin); R12=cursor siguiente limitado al fin. Lee +0x60 en 6a2980 y 6a29b8. Si no hay espacio, el backedge real 6a29c7→6a29a0 repite; el camino con evento puede llamar `[evento.vtable+0x18]`, mientras que el camino sin evento llega directamente al sondeo. 6a29cc escribe el puntero RBX en `[R14]`; 6a29d1 hace MFENCE; 6a29d4 publica R12 en `[B+0x50]`. El slot queda utilizable por consumidor solo después de observar esa publicación.

Consumidor `_fn_0x791000`: 792129 lee publicado, 79212d MFENCE; compara con +0x60 y trata vuelta al inicio mediante 792147 (otras copias: 792242/7922c1/7923b1). Cuando hay al menos8 bytes disponibles, 792160 MFENCE precede a la carga del puntero `[cursor_consumido]` en 792176. 792183 avanza +0x60 con ADD ordinario; 792190 decrementa contador con LOCK si el puntero no era nulo. Hay tres bloques adicionales equivalentes: cargas de payload 792267/7922ee/7923d6, avances 792271/7922f8/7923e0 y LOCK DEC 79227a/792305/7923e9. No es solo un store de inicialización o destructor.

El puntero se conserva en R13 (o R15) antes de devolver el slot al productor; luego se clasifica por el campo del objeto +8 y se copia a una de cuatro listas de próxima ronda (79221b o79238a). Devolver el slot no libera el objeto apuntado: el contenido del slot es un puntero, no el objeto ni una copia de su memoria. El consumidor puede seguir leyendo el objeto tras avanzar +0x60 porque guarda el puntero en su propio registro/lista. El productor no recibe propiedad de destrucción del objeto al recuperar espacio.

La vida estructural del buffer llega al destructor B `_fn_0x6a2a40`: lee +0x40 y lo entrega al liberador virtual, después libera listas +0x20/+0x10; el destructor con borrado es `_fn_0x6a2b40`. El padre conserva B en la pila hasta sus llamadas de destrucción 7926ef…79278d. Las rondas observan W+8, drenan el anillo y destruyen W antes de retirar su slot (792290…792413). Esto acredita la separación de propietario B/buffer frente a usuario W. No acredita por sí solo que el flag W+8 publique toda finalización, que no exista otra referencia escapada ni que otro hilo nunca destruya un objeto del payload. Ese contrato del pool/gestor de objetos queda fuera de esta prueba estática: no declarar vida segura global ni un refcount de objetos basándose en B+0x78.

## Sincronización efectiva y propuesta acotada

La evidencia emitida ARM64 conserva el orden explícito de ida: 6a29cc es STR del puntero; 6a29d1 es DMB ISH; 6a29d4 es STR del cursor. El consumidor carga +0x50 con LDR y ejecuta DMB ISH en 79212d antes de acceder al payload; lo mismo en 792228/7922a7/792397, además de las DMB de los bloques de lectura. Este patrón barrera antes de publicación / barrera después de observación ya existe; no proponer una acquire adicional en todos esos sitios por ignorar los MFENCE. Se conserva incluso con orden ordinario F4 desactivado.

La vuelta no tiene la misma garantía: 792176 LDR payload → 792183 LDR/ADD/STR de +0x60, sin DMB intermedia ni STLR. El LOCK DEC posterior emite LDADDAL sobre +0x78, pero el productor que reutiliza el slot no adquiere ese contador: consulta +0x60 con LDR ordinario. La operación atómica posterior sobre otra dirección no acredita la publicación previa del cursor consumido. La DMB anterior a la carga de payload tampoco basta para ordenar esa carga posterior frente al store posterior. La ruta de puntero nulo omite incluso LOCK DEC.

Para revisión N1.4: mantener las barreras de ida y convertir cada avance/reinicio visible de +0x60 en publicación release después de terminar la lectura del slot; adquirir +0x60 en ambos sondeos 6a2980/6a29b8 antes de permitir reescritura. Cubrir las cuatro copias de avance y los cuatro reinicios, no solo el primer bloque. Reutilizar el mecanismo de selección por PC y secuencias de T2423; conservar MFENCE guest y flags aritméticos al bajar ADD a store-release. No sustituir ADD por un RMW atómico sin probar multiplicidad de consumidores. Validar independientemente alineación/lifetime y que cada reinicio pueda publicarse sin cambiar la lógica de wrap.

Resultado: identificada la pareja y su alias estático; retirada la incertidumbre sobre quién consume +0x50 y avanza +0x60. Permanecen la validación física/estrés de orden inverso y el contrato de vida/completion del pool; ningún cambio de barreras se implementa en T3398. Es propuesta para revisión obligatoria previa a N1.4, no PASS de protección del hito.
