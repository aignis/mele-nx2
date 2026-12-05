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

## T3417 — cierre de la frontera del pool

Reproducir: `python scripts/t3398/pool.py --root V:/masseffect/me1-sw2 --elf C:/src/games/me1/eboot.bin`. Ejecuta también las dos pruebas anteriores; genera `out/t3417/proof.json`. Comprueba seis unidades seleccionadas, 61 sitios adicionales, cuatro vtables contra ELF e imagen guest y los destinos directos del constructor/entrada. Se conservan las secciones anteriores como evidencia de lo que estaba pendiente; esta sección sustituye únicamente la frontera de tipo/callback/completion del pool. No amplía el contrato de vida de los pointees.

### Tipo y construcción acreditados

No se toma una vtable vecina por similitud. `_fn_0x6a4c50`, inicializador estático, carga en6a4d77 la dirección **0x23da158** y la instala en el global **P=0x267d870** mediante6a4fa3. P es exactamente el pool pasado en79112f/791148, 791811 y7920a5/792547. La vtable P contiene `[163f590,163f5c0,163f630,7af750,7af940,7afa50,7afb10,7afc50]`; por tanto pool+38 es `_fn_0x7afc50`. El global del archivo plano contiene cero antes de ejecutar el inicializador: no se presenta ese cero como prueba de una vtable residente ni se depende de una captura de direcciones runtime.

El padre llama directamente a `_fn_0x163f630(P,4,0x78,0x5000,0)` en791148 al inicializar el pool. Esa función asigna cada worker **T** de0x50 bytes, carga **vtable0x23da118** en163f773 y la instala en163f784, llama a su inicializador `_fn_0x163f170` en163f7be y, si tiene éxito, incorpora T a la lista libre P+28/P+30 en163f803. No se hereda el tipo de una llamada indirecta desconocida.

La vtable T contiene `[163f020,163f0b0,163f170,163f380,163f420,163f480]`: **callback+20 = `_fn_0x163f420`**. El inicializador guarda P en T+38 (163f1b5), construye evento T+8 y mutex T+30, y entrega al creador de hilo el entry **0x163f490** y argumento T (163f293/163f2a0/163f2a6). Se identifica el tipo por esta construcción y tabla, sin atribuir un nombre de clase de motor no presente en los símbolos.

### Cola y publicación del trabajo

| Etapa | Alias y condición acreditados | Sitios |
|---|---|---|
| Entrega con worker libre | `_fn_0x7af940` conserva W en R14; toma T del último elemento de P+28, decrementa P+30 y llama a T.vtable+20 con RSI=W | 7af952,7af989,7af991,7af9c4,7af9c7 |
| Entrega sin worker libre | El mismo W se agrega al array de trabajos P+8, número P+10 | 7af9f2…7afa29 |
| Callback concreto | `_fn_0x163f420(T,W)` conserva W en R15 y lo escribe en T+28; después señala T+8 mediante virtual+18 | 163f42f,163f453,163f46c…163f47b |
| Consumo en hilo T | Tras esperar evento T+8, `_fn_0x163f490` toma W de T+28, ejecuta W.vtable+10 y después W.vtable+20; borra T+28 | 163f4cb…163f4d7,163f500…163f519 |
| Retirada de cola siguiente | El hilo llama a P.vtable+38 con RSI=T. `_fn_0x7afc50` toma W del primer elemento P+8, desplaza restantes y decrementa P+10, luego vuelve a T.vtable+20 con ese W | 163f55e…163f568;7afc9c/7afca0,7afca5…7afcbe,7afcf2…7afcfc |
| Retorno a libre | Si no hay trabajo en cola, `_fn_0x7afc50` inserta el mismo T en P+28/P+30 | 7afd27…7afd5f |

Las modificaciones de cola/lista libre usan el mismo guard **P+48**, en `_fn_0x7af940` y `_fn_0x7afc50`; no se confunde con el guard P+50 de la lista general de workers. El callback y el consumidor de T+28 usan el mismo guard **T+30**: ambos llaman a `_fn_0x1cf4aa0` sobre guard+8 cuando el owner no coincide, y a `_fn_0x1cf4990` en la salida de profundidad cero (callback163f446/163f467; hilo163f4ef/163f54e). El camino reentrante usa owner/profundidad del guard. Esto localiza la sincronización de publicación en los mutex guest concretos, además del evento; no interpreta los accesos ordinarios a T+28 como si fueran una cola sin cerrojo. El contrato HLE de esas funciones/eventos no se vuelve a auditar aquí. El padre no adquiere T+30 para sondear W+8, por lo que ese mutex no sustituye el contrato de completion descrito abajo.

### Ejecución, último acceso y completion

W.vtable0x2235288 tiene cinco slots relevantes: `[6a2360,6a2370,6a23d0,6a2860,6dae70]`. El slot+20 omitido en la primera lectura de cuatro entradas es precisamente **`_fn_0x6dae70`**, llamado por163f516 tras el retorno de Run en163f50c. La vtable de semillas0x22352e0 comparte ese mismo método de completion.

El método distingue dos contratos mediante **W+10**. Si no es cero, decrementa con LOCK el contador apuntado y salta al destructor virtual W+8 (6dae79…6dae7f). Ese camino autodestructivo **no** corresponde a los cuatro W de esta pareja: el padre fija W+10=0 en7912db/79146a/7915f9/791788 y también en7924b1 para las rondas nuevas. Run solo toma B desde W+18 y ningún método del recorrido cambia W+10. Para estos W, 6dae77 salta a6dae82 y **6dae87 ejecuta `XCHG [W+8],EAX`, EAX=1**. La emisión seleccionada es **`SWPAL w19,w17`**, RMW acquire/release de32 bits. No es un store ordinario ni falta la mitad release de la pareja.

El orden del camino concreto es Run(B) → retorno → lectura de W.vtable → completion → SWPAL W+8=1 → RET. Todos los accesos a B del recorrido y de sus helpers terminan antes del retorno de Run6a2849; el último tramo que aún puede tocar B es la limpieza B+10/+18/+1c y su helper opcional6a27d8 (store directo6a27d1), no la liberación del array temporal de stack6a2820. No se atribuye un único último PC de B a todos los caminos. Completion no toca B. El último acceso a la memoria de W en este camino es el SWPAL6dae87. Tras él, el worker borra **su propio** T+28 en163f519 y solo accede a T, guard y pool para buscar siguiente trabajo; no vuelve a dereferenciar W/B. Conservar unos instantes el valor numérico W en T+28 hasta ponerlo a cero no prolonga un uso del objeto W por ese código.

### Sondeo del padre: qué orden ya existe y qué queda sin acreditar

El padre observa completion en792294 (`CMP [W+8],0`), emitido como **LDR w17 ordinario**. Cero vuelve a792108 sin retirar W. Distinto de cero conduce a79229e, carga **la instantánea final de B+50 en7922a3 con LDR x22**, y solo **después** ejecuta DMB ISH en7922a7. Drena y retira W como se acreditó en T3409.

La release de SWPAL más la observación de W+8 seguida de ese DMB sí aporta orden a los accesos posteriores a la barrera y a la eventual retirada; no queda un callback indirecto desconocido que pueda seguir usando W/B después de publicar completion en este camino. Pero **la carga de B+50 precede a esa barrera**. No se acredita que el cursor usado para decidir «drenaje final vacío» ya refleje la última publicación del worker al observar W+8=1: una dependencia de control no ordena por sí sola esas dos cargas ARM64. El DMB posterior al cursor tampoco corrige retroactivamente la instantánea. Es una carencia del orden del drenaje final, distinta del contrato de vida de los pointees y distinta de afirmar que falta release en completion.

Para revisión N1.4, la propuesta queda ahora localizada: adquirir W+8 en792294, o colocar una barrera acquire tras observarlo y **antes de7922a3**. Conservar SWPAL6dae87 y los MFENCE guest de publicación/consumo del cursor. No añadir una release en un store supuesto del worker ni usar su flag de apagado T+20 como completion de W. Las restauraciones T2407 de stop/fin de hilo en code369 no convierten el sondeo792294 de code151 en acquire. La devolución de slots B+60 conserva la carencia independiente ya descrita en T3398; no se implementa ninguna de estas propuestas.

Identidad de código decisiva: code369 seleccionado procede de **out/t2407-worker-order**, code139 de **out/t2416-io-counter-acquire**, no de los archivos históricos de T2354. `pool.py` compara sus fuentes con recibos de compilación y los objetos con T3264 y LOAD Thor T2592. Los cuatro restantes son135/151/152/153 T2354, con sus recibos. No se confunde una tabla histórica de replacements con la selección final.

Resultado T3417: resueltos tipo T, callback, ambas rutas de cola, ejecución y completion de los W concretos; última referencia al backing delimitada antes de la release. Pareja física de completion identificada (SWPAL del worker, LDR/DMB del padre), con acquire pendiente **antes de la instantánea final del cursor**. La corrección del orden ARM64 no se declara PASS ni se prueba en QEMU/consola; es entrega estática. Gestor de pointees fuera de alcance; corpus/runtime/NRO intactos y N1.4 sigue bloqueada.

## T3423 — frontera de callers que modifican la tabla

Contexto recibido de T3420: G=`*0x273e758` excluye al padre y al destructor `_fn_0x790890`. Se conserva ese resultado, sin convertirlo en una afirmación de que toda destrucción o instalación en la tabla pasa por ese destructor. Esta ampliación comprueba únicamente las entradas/callers de `_fn_0x769fa0` y `_fn_0x77d2d0`; no sigue otras interfaces del gestor.

Reproducir: `python scripts/t3398/tables.py --root V:/masseffect/me1-sw2 --elf C:/src/games/me1/eboot.bin`. Genera `out/t3423/proof.json`: cuatro unidades seleccionadas (129/148/149/193), 27 sitios, métodos completos como instrucciones, tabla virtual de la entrada de destructor y callers descubiertos. Verifica fuentes/recibos/objetos T2354 contra selección T3264 y LOAD Thor T2592. Ejecuta también la prueba original T3398. El índice amplio se busca en fuentes históricas T2354 y se etiqueta como **descubrimiento**, no como auditoría de todos los callers efectivos del ejecutable final.

### Dos mutadores y sus condiciones

`_fn_0x769fa0` conserva el objeto en RBX y su índice en objeto+8. Solo llega a la retirada si índice!=-1, el test de769fc0 permite la ruta y el de769fcd no la inhibe. Tras el protocolo opcional de finalización del objeto, 76a011 carga `[0x273e510]` y **76a01a pone a cero la entrada de ese índice**; luego agrega el índice a la lista libre. No toma G en su cuerpo según el análisis precedente. Una espera virtual objeto+68 comprueba estado del objeto, no acredita por su nombre ni por su offset exclusión de la tabla frente al padre.

`_fn_0x77d2d0(objeto,índice)` obtiene un índice de las rutas existentes si recibe -1; si ya recibe uno utilizable, puede ir directamente a la instalación. 77d2f2 carga **el mismo `[0x273e510]`** y **77d2fc escribe el objeto en tabla[índice]**;77d300 guarda el índice en objeto+8. Tampoco toma G en su cuerpo. No se transforma la instalación de una dirección en prueba de retención del objeto ni de exclusión durante su futura retirada.

### Instalación: tres obligaciones de entrada concretas

| Caller seleccionado | Sitio hacia `_fn_0x77d2d0` | Frontera que falta acreditar |
|---|---|---|
| `_fn_0x76e0c0`, code148 | Tailcall76e664; RDI=R12, ESI=-1 desde76e64e/76e651 | Contrato de entrada que mantenga G o retención/exclusión equivalente hasta la instalación. El epílogo devuelve el stack sin adquirir G |
| `_fn_0x7723a0`, code149 | CALL77588a; objeto R15, índice del slot de pila+48 | Mismo contrato para esa entrada/camino; antes hay hook virtual+48 en775874 y helper77587a, sin demostrar que alguno entregue un préstamo de G que cubra la llamada posterior |
| `_fn_0xa2bf30`, code193 | CALLa2c335; objeto R14, índice=-1 | Mismo contrato; los helpers/virtual+198 de a2c31e/a2c326 no acreditan por sí mismos que la exclusión se mantenga después de retornar |

Los tres métodos completos no contienen una carga RIP directa de G ni llamadas directas a `_fn_0x1cf4aa0`/`_fn_0x1cf4990`. Esto es un hecho local comprobado, **no** una prueba de ejecución sin G: el caller exterior puede mantenerlo, y una función llamada puede tener un contrato que aún no se ha resuelto. No se acredita dominancia interprocedimental ni retención equivalente para esas tres entradas. El índice histórico solo encuentra esos tres sitios directos; no descarta direcciones escapadas ni entradas indirectas adicionales. La frontera bloqueante queda en los contratos de esas entradas y sus helpers/hooks concretos; no se abre otra búsqueda recursiva.

### Retirada: una entrada virtual concreta deja abierta la cobertura

El índice histórico descubre 2191 sitios directos hacia `_fn_0x769fa0`, cada uno en un caller distinto. No se atribuye a todos el guard de `_fn_0x790890` ni se intenta demostrar de nuevo el ciclo de vida global.

Un testigo acotado y seleccionado es **`_fn_0x643e50` (code129)**. Instala su vtable **0x2233268** en643e56/643e67; el ELF original y la imagen guest contienen `[643e50,643eb0]` en sus dos primeros slots. Por tanto existe una entrada virtual de destructor concreta, no una arista inventada a partir de offsets. El caller hace TEST objeto+12,bit0 en643e6e. Si el bit está puesto,643e72 salta directamente a643e9e y el epílogo acaba en **tailcall643ea7→769fa0**, sin ninguna llamada intermedia que adquiera G. La otra rama sí llama helpers y espera estado virtual antes de llegar al mismo tailcall; eso no demuestra el contrato de la rama que los omite.

Frontera exacta: el despacho hacia vtable0x2233268.slot0/slot8 y el contrato de entrada de643e50/643eb0. No se acredita que toda invocación mantenga G ni una retención equivalente que impida retirada frente al lector. Esa ausencia de prueba **no demuestra** que la entrada sea llamada realmente sin G: una invocación concreta desde el destructor protegido de T3420 podría estar cubierta. Tampoco identifica un refcount equivalente por el bit probado o por la espera. La condición «todos los mutadores de tabla están excluidos por G» sigue sin quedar probada por estos datos, con un punto de obligación reproducible.

### Separación de las virtuales objeto+248 y conclusión acotada

Las dos rutas anteriores modifican el array global0x273e510. Las referencias que devuelve el método virtual **objeto+248 en6a248f** pertenecen a otra interfaz: no se les transfiere el resultado de G ni se las usa para justificar ninguno de los callers anteriores. Esa interfaz sigue pendiente y no se ha rastreado en T3423.

Resultado: no se acredita exclusión completa ni retención equivalente en las entradas examinadas. Quedan localizadas tres obligaciones de instalación y una entrada virtual concreta de retirada que impiden cerrar la cobertura del guard. Se entrega esta frontera estática sin continuar con otro rastreo, sin afirmar una carrera física ni invalidar la pareja protegida padre/790890 de T3420. No se modifica corpus/runtime/NRO, ni el acquire de T3417; N1.4 sigue bloqueada.


## T3428 — interfaz objeto.vtable+0x248 y referencias prestadas

Reproducir: `python scripts/t3398/virtual_refs.py --root V:/masseffect/me1-sw2 --elf C:/src/games/me1/eboot.bin`. Genera `out/t3428/proof.json` y ejecuta también la prueba original T3398. Verifica cinco unidades seleccionadas (129/135/140/151/162), 65 sitios, fuentes/recibos/objetos T2354 contra selección T3264 y LOAD Thor T2592; compara tres tablas completas hasta su slot+248 entre ELF y la imagen guest. Es prueba estática de interfaz y fronteras, no ejecución ni PASS de seguridad nativa.

### Procedencia del receptor y condición real de despacho

El receptor **O** no es W ni B. Run recibe W; 6a23f3 obtiene B=W+18 y 6a23fc/6a2404 conserva la dirección de B+10. En cada iteración, 6a243a/6a2442 carga ese array y **6a2445 toma O=array[i]**. La lista contiene semillas de la tabla global y referencias de rondas anteriores, según T3398/T3409. No hay un filtro de tipo concreto que reduzca esa procedencia a una sola vtable.

6a2473 carga M=[O+58]; 6a2477 comprueba **M+220,bit2**. Solo si está puesto se llega a6a2485 (vptr=[O]),6a2488 (RSI=&D) y **6a248f CALL [vptr+248]**, manteniendo RDI=O. Si el bit está a cero,6a2483 salta a6a24f0 y omite la interfaz. Ese bit habilita el recorrido virtual, pero no identifica por sí mismo el tipo ni una retención. M es un objeto de metadatos procedente de O+58; no se atribuye una clase por nombres ni por tablas vecinas.

### Destinos condicionales acreditados, sin inventar un conjunto dinámico cerrado

| Vptr instalado y prueba de instalación | Slot+248 en ELF e imagen | Comportamiento seleccionado |
|---|---|---|
| 2233268, destructor643e50: LEA643e56 y store643e67 | 63e130 | Solo RET: no añade referencias ni cambia D |
| 2238d18, destructor6eaa80: LEA6eaa8a y store6eaa94 | 6e90b0 | Enumera referencias de estructuras del receptor y las entrega al helper792bc0 |
| 2252018, destructor843b30: LEA843b37 y store843b41 | 838d10 | Enumera el array de una estructura apuntada por O+d0 y entrega sus elementos al mismo helper |

Estas instalaciones acreditan tablas reales usadas como vptr, y el ELF acredita exactamente sus destinos por offset. **No prueban que un O con cada una de esas tablas llegue efectivamente a6a248f**, ni que el bit de metadatos está puesto para él. Una instalación en destructor tampoco demuestra la vtable de un objeto vivo durante el recorrido. Los destinos son condicionales al vptr y al gate anteriores; no se transforma el destructor testigo en prueba de reachability desde una semilla.

Para hacer reproducible la amplitud de la frontera, el lector añade un índice de descubrimiento sobre PT_SCE_RELRO: cabecera cero/cero, 74 punteros consecutivos dentro del rango de código y slots+10/+18 iguales a63db30/63db40. En este ELF encuentra **2157 candidatos y40 destinos distintos en+248** (2092 candidatos comparten63e130). El JSON conserva todas las direcciones y los recuentos por destino. Es una heurística de bytes, no RTTI, ni catálogo exhaustivo de vtables, ni conjunto de tipos que alcance esta llamada: puede omitir tablas con otros slots, entradas secundarias o ceros, y la coincidencia de dos slots no prueba herencia. No se asigna a los40 destinos el contrato de los dos enumeradores examinados.

### Contrato observable del descriptor y de sus elementos

D vive en la pila de Run, en RBP-40. Se inicializan sus16 bytes a cero en6a23e8/6a23f7 y se pasa su dirección en RSI. El consumo demuestra el layout **{u64* data en+0, i32 count en+8, i32 capacidad/banderas en+c}**, no un array de objetos completos. 6a2495 prueba count; 6a24a0 carga data y6a24aa aplica el desplazamiento del elemento.6a24ad llama a6a2870(B,&data[i],0), con paso8 en6a24b9 y backedge6a24c0→6a24a0. La función recibe la dirección del slot, no solo el puntero: puede poner ese slot temporal a cero. Esto no demuestra que haya borrado el campo original del objeto desde el que el enumerador copió la referencia.

Tras el consumo se pone count=0 en6a24cd. Si el campo+c es negativo,6a24d4 no toma el salto y6a24d6…6a24e8 llama al helper de almacenamiento con elemento de tamaño8, poniendo antes ese campo a cero; no se deduce una política completa de propiedad del array de ese bit. Al terminar Run,6a27dd vuelve a poner count=0 y6a27e5/6a281b/6a2820 entregan **data** al liberador virtual del asignador. No hay un bucle de destructores de pointees en esa limpieza. D puede reutilizar su almacenamiento entre receptores; el destino63e130 no escribe D y por sí mismo no introduce nuevas referencias.

En **6e90b0**, el receptor se conserva en R12 y la salida D en su slot de pila-30. La enumeración con máscara acaba leyendo el array O+1c0: el índice se multiplica por3 en6e9213 y **6e9217 lee array[24*índice+8]**. La segunda lista usa O+210, lee su puntero en6e936b y avanza16 bytes entre entradas. Ambas rutas llaman a792bc0 con RDI=D y RSI=puntero (6e921c/6e936f). La selección de elementos depende además de máscaras/cantidades del receptor; no se afirma que copie todo su almacenamiento.

En **838d10**, se toma S=[O+d0]; si S y su count en+c0 permiten la ruta, se toma **S+b8** como base y se leen punteros u64 con índice*8 en838d40/838d4a. D se conserva en R14;838d47/838d4e pasan D y el puntero al mismo792bc0. Ninguno de estos dos enumeradores adquiere directamente G ni sus mutex. Eso no niega que el padre, en otro hilo, mantenga G durante todos los trabajos como en T3420; falta acreditar que los escritores relevantes cooperen con ese guard.

**792bc0** conserva el valor RSI en RBX y D en R14. Puede rechazar nulos o elementos según modo/rango/banderas globales. La ruta de marcado prueba bit33 de objeto+10 (792bf7/792bfb), lo borra con store ordinario en792c0f, y agrega el mismo RBX a D.data[índice] en792c48. El índice procede del count anterior (792c13), count se incrementa en792c1b y los helpers792c2d/792c40 amplían almacenamiento de elementos de8 bytes si hace falta. Los límites/modos y el marcado son criterios del recorrido: **no son un retain ni un refcount**. No hay incremento/decremento de un contador del pointee ni toma directa de G/mutex en este helper; sus asignadores siguen siendo interfaces externas, y no se deduce exclusión global de esa ausencia local.

Por tanto, para estas dos implementaciones hay **copia de referencias prestadas** a un contenedor temporal. El consumidor6a2870 copia después el u64 del slot en6a287b y puede publicarlo en B+10/anillo y rondas posteriores. Liberar D.data o devolver un slot del anillo solo devuelve almacenamiento del contenedor: no autoriza destruir ni reutilizar el objeto. B+78 cuenta pendientes del anillo; el bit33 del objeto es marcado de selección, y ninguno acredita retención destructiva.

### Frontera exacta que permanece

1. **Destinos efectivos**: acreditar los vptr que llegan a B+10 desde las semillas y rondas, y el gate M+220,bit2 para cada familia necesaria. Con procedencia abierta a referencias de otros objetos, no es correcto reducir6a248f a63e130 ni a los tres ejemplos. Los39 destinos adicionales al RET del índice son candidatos de descubrimiento; los restantes contratos no están auditados aquí.
2. **Lectura de las fuentes**: para6e90b0, estabilidad de arrays/máscaras del receptor (+1c0/+1d0/+1e0/+1e8 y+210/+218); para838d10, estabilidad de [O+d0] y su array+b8/count+c0. Falta el contrato de los escritores que impida mutación, realloc o destrucción concurrente mientras se leen. Una copia de punteros a D no demuestra que la fuente se mantenga válida durante la copia.
3. **Vida de cada pointee copiado**: exclusión de su destrucción/reutilización hasta que acaben todos los usos del padre y las rondas, o retención equivalente acreditada. El G del padre solo cubre mutadores que cooperen con él; T3420 no se extiende automáticamente a los escritores de estas estructuras ni a los destinos no examinados. No se ha encontrado aquí un evento de release de referencias que permita dar por probado un retain previo.

Resultado: interfaz, procedencia abierta del receptor, tres destinos condicionales y contrato local de dos enumeradores más el append acreditados. La exclusión/retención completa queda pendiente en esos tres puntos, sin afirmar ejecución sin G ni una carrera física. Esto sustituye únicamente la frontera «virtual+248 no examinada» de T3423 por obligaciones concretas; se conservan las fronteras de tabla de T3423 y de orden de T3417. No se modifica corpus/runtime/NRO ni se implementa N1.4; #127 no se declara protegido.
