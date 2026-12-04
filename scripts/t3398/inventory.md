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

## T3409 — vida del backing y de las referencias

Reproducir la ampliación con `python scripts/t3398/lifetime.py --root V:/masseffect/me1-sw2 --elf C:/src/games/me1/eboot.bin`. Ejecuta también la prueba original y escribe `out/t3409/proof.json`. Comprueba tres unidades seleccionadas (135/151/152), 64 sitios adicionales, las vtables B y del trabajo de semillas en ELF e imagen plana y el retorno CFG desde el sondeo de completion hasta la retirada de W. La selección de code_152 se verifica con la misma cadena recibo T2354 → objeto T3264 → LOAD Thor T2592. No compila ni modifica inputs. La evidencia distingue hechos locales y contratos externos no demostrados; no es PASS de seguridad nativa.

### Tres propiedades distintas

| Recurso | Propietario local y usuarios | Evento de devolución o retiro |
|---|---|---|
| Slot u64 del anillo | Productor W publica; padre `_fn_0x791000` consume | Copiar el u64 al registro y publicar +0x60 devuelve solo el almacenamiento de ese slot; adquirir ese cursor habilita sobrescribirlo |
| B, buffer +0x40 y arrays +0x10/+0x20 | Padre reserva/conserva B; W toma prestado B mediante +0x18; trabajo de semillas mediante +0x28 | Completion observado, drenaje y retirada de todos los W, ausencia de listas pendientes, y llamada del padre a destructor B; allocator recibe las asignaciones, sujeto al contrato de completion |
| Objeto cuyo puntero viaja | Referencia prestada desde tabla global o un campo de otro objeto; recorrido y padre la copian | No aparece transferencia de propiedad destructiva ni evento de liberación del objeto en el protocolo del anillo; +0x60, +0x78 y liberación de arrays no autorizan reutilizar el objeto |

### Reserva, uso y destrucción del backing

El padre llama al asignador virtual +8 para B de 0x80 bytes (79118d/791199), y de nuevo para el buffer de 0x1000 alineado a8 (7911f7…791203). Instala inicio/fin y cursores (79120d…791224), y conserva B en su slot de pila. Esto se repite para los cuatro B identificados arriba. No hay un asignador de objetos del payload en esa construcción: el buffer almacena sus direcciones.

La vtable B **0x22352c0**, instalada por 79119c/7911af, contiene `[6a2a40,6a2b40,0,0]`. Por tanto, las llamadas del padre a slot+8 (7926f7/792729/79275b/79278d), con B recuperado de S+40/50/60/70, ejecutan el destructor con borrado `_fn_0x6a2b40`. No se deduce el tipo solo por un nombre cercano.

`_fn_0x6a2a40` entrega exactamente `[B+40]` al asignador por vtable+20 (6a2a54→6a2a8a→6a2a8f); hace lo mismo con arrays +20 y +10 en 6a2ad5/6a2b23. `_fn_0x6a2b40` incorpora esas mismas liberaciones (buffer 6a2b8f) y al final entrega B mismo al asignador (RSI=RBX en6a2c53; carga virtual +20 y salto6a2c60). No recorre elementos ni llama destructores sobre los punteros del array/anillo. `_fn_0x6a2370`, destructor con borrado de W, entrega W al mismo interfaz (6a23b0…6a23bf), sin destruir B ni un pointee. La llamada virtual acredita el traspaso al asignador; su política interna y el instante de una futura reasignación quedan tras esa interfaz.

No se libera ni reasigna el backing del anillo entre rondas: se mantiene el B de la pila y se crea un W nuevo que recibe ese mismo B (7924a2→7924c7). En cambio, los arrays de próximas referencias sí pueden crecer: 7921fc/792213 y79236a/792381; después de copiarlos a B+10 con 792513, se pone su número de elementos a cero en792523. Cero elementos es reutilización del contenedor, no destrucción de los objetos que sus punteros señalaban. Las liberaciones finales 7925a8/792602/79265c/7926b6 reciben los arrays S+b0/a0/90/80.

### Qué cierre exige el padre y dónde termina la prueba del pool

Si W+8 es cero en792294, la arista792298 vuelve a792108 y mantiene W activo en su slot. Si es distinto de cero, vuelve a leer +50 con MFENCE en7922a3/7922a7 y consume los slots restantes mediante los bloques7922d5…7923ed. Solo la salida del drenaje llega a792400/792410, destructor W; 792413→792100 borra el slot de W de la pila. Se acredita esa ruta en el CFG emitido, además de los destinos relativos x86. Tras el barrido de los cuatro W, 79243a...792553 recorre las cuatro listas de siguiente ronda y los slots W. R14 cuenta parejas sin W ni lista pendiente: 792440/792444 incrementan cuando RAX, el W del slot, es nulo. Si hay lista y no W se crea/publica un nuevo W y ese caso salta el incremento. Al cerrar el barrido, 792450 vuelve a7920de; solo R14=4 toma7920e7 hacia792558 y las liberaciones finales. En otro caso repite el sondeo. No se deduce el cierre de un solo W+8 ni de un contador del anillo a cero.

Esto demuestra la condición **que usa el padre**, no que W+8 equivalga por sí mismo a un join con todos los accesos del worker publicados. `_fn_0x6a23d0` termina limpiando/reutilizando su lista B+10 (6a27b1…6a27d8), libera su array temporal de referencias (6a2820) y retorna; no escribe W+8. La publicación inicial/pósterior de W pasa por `_fn_0x7af940`: retiene el W recibido en R14 (7af952); o lo encola en7afa29, o llama al método +20 de un worker obtenido de la lista libre, pasando W en RSI (7af9bd…7af9c7). **Frontera exacta pendiente**: tipo concreto y callback +20 de ese worker, retirada de W de la cola, último acceso a W/B y store final de W+8. Es el contrato acotado necesario para convertir el cierre local observado en liberación segura bajo hilos nativos. No se afirma que la cola o ese flag carezcan de sincronización; esta evidencia no resuelve esa ruta indirecta.

Los cuatro trabajos iniciales de semillas usan asimismo ese pool, con B en trabajo+28 (791802→791847 y tres copias). Sus flags +8 se sondean antes de publicar los W de recorrido. También necesitan ese contrato de completion para que las listas B+10 iniciales estén publicadas. El guard del padre tomado en791035…79104f y liberado en7927e6…7927fb no demuestra exclusión con todos los destructores externos: aquí no se ha acreditado que estos adquieran el mismo guard.

### De dónde vienen y adónde van los objetos apuntados

La vtable del trabajo de semillas **0x22352e0** contiene `[6a2c70,6a2cf0,6a2da0,6a2860]`. Su Run `_fn_0x6a2da0` obtiene punteros desde el array global cuya dirección se carga en6a2e30 (`[RIP+0x209b6d9]`, global0x273e510) y lee el elemento en6a2e40. Tras filtros de flags, toma B desde trabajo+28 en6a2e8e y guarda el mismo RBX en B+10 (6a2ecc). La reserva original y eventual destrucción/reasignación de **esos objetos** están fuera de la tabla y del método Run: identificar el array no identifica a todos sus escritores ni al dueño de los pointees.

El recorrido posterior `_fn_0x6a23d0` toma esas semillas de B+10 y obtiene más referencias por un método virtual de objeto+248 (6a248f), campos individuales del objeto (6a2668/6a26b9) y arrays de referencias (6a2700…6a270f). `_fn_0x6a2870` recibe la dirección del campo en RSI y lee `RBX=*RSI` (6a287b). Puede anular ese campo (6a28b7), modifica flags del pointee en+10 (6a28f9), y lo guarda en B+10 o en el anillo. Los filtros y bits del recorrido no constituyen una prueba de retain/release: no hay incremento de un contador del objeto en esa publicación. B+78 pertenece al anillo, no al objeto.

En el consumidor, 7922ee copia el puntero a R15, 7922f8 devuelve slot, 792305 decrementa B+78 y **después** 792310 lee objeto+8 y79238a guarda el puntero en la siguiente lista. La primera pareja R13 hace lo mismo en792176…79221b. En la siguiente ronda792501…792513 copia esos u64 de vuelta a B+10. Por ello ni «slot devuelto», ni «contador del anillo a cero», ni «worker anterior completado» implican que el pointee haya dejado de usarse por el padre o por la ronda siguiente. Tampoco limpiar el campo original demuestra que las copias retenidas desaparezcan.

**Frontera exacta para los pointees**: contrato del gestor que mantiene válidas las entradas0x273e510 y las referencias entregadas por+248/campos durante este recorrido; reserva/liberación y exclusión de mutadores frente a ese contrato. No se conoce aquí un evento que habilite liberar/reutilizar esos objetos. Esta es una frontera estática identificada, no una exigencia de demostrar toda la aplicación ni una atribución de un fallo real. Puede cerrarse con un contrato del gestor o una exclusión/retención acreditada en esas interfaces, sin enumerar todos los objetos del juego.

### Release/acquire por cada contrato; sin implementación N1.4

1. **Ida de slot**: conservar el orden ya emitido STR payload→DMB ISH→STR B+50 y LDR B+50→DMB ISH→LDR payload. Publica el puntero y las escrituras previas del productor; no crea propiedad ni prolonga la vida del pointee por sí solo.
2. **Devolución de slot**: release en los cuatro avances y cuatro reinicios visibles de B+60 después de las lecturas que autorizan devolver espacio; acquire en6a2980/6a29b8 antes de permitir reescritura. El evento liberado es el fin de lectura del u64, no el fin de uso del objeto. El LOCK DEC posterior sobre otra dirección no sustituye este enlace.
3. **Préstamo W/B y liberación del backing**: publicación sincronizada de W/B inicializados en la cola; completion release después del último acceso del worker a W/B y acquire al observarlo en el padre antes del drenaje final, destructor W y eventual destructor B. Acreditar el callback pendiente antes de elegir PCs concretos; no insertar una barrera solo en el sondeo suponiendo una release desconocida al otro lado. El DMB tras B+50 no prueba por sí mismo ese contrato separado.
4. **Vida del pointee**: una barrera no evita liberación concurrente. Hace falta el contrato de propiedad/exclusión/retención del gestor en las interfaces anteriores. No recomendar liberar referencias al devolver slot ni tratar B+78 como refcount.

Resultado T3409: propietarios locales, procedencia de referencias, retiro y reutilización del backing/slots acreditados hasta interfaces concretas. Se delimita la condición de completion que falta en el pool y el contrato del gestor de pointees que esta ventana no demuestra. No se cambia corpus, runtime, NRO ni barreras; N1.4 sigue sin autorización y #127 no se declara protegido.
