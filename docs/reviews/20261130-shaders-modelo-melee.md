# Preparación de shaders: lo que aporta el port de Melee (30-11-2026)

Orquestador: el usuario preguntó si conviene preparar los shaders en la consola antes de abrir el juego o terminar antes el importador de PC. El auditor externo ha revisado [melee-switch2-port](https://github.com/Prlxd/melee-switch2-port), un port de Melee a la Switch 2 que corre con kaiHEN, OunceVK y NVK, y lo ha contrastado con nuestro estado. No ha modificado ningún árbol del equipo.

## Conclusión

No hay que elegir entre las dos vías. El código máquina final siempre se compila en la consola: lo genera NVK y no se puede producir en PC, y el 83 ya lo hace al arrancar. La decisión real es **de dónde sale la lista de shaders con su estado de ejecución**. Propongo usar como base lo grabado en la consola, que es lo único con acierto garantizado, y el productor de PC solo como complemento medido.

## Cómo lo hace Melee

1. **Grabación en consola.** Un modo de barrido (`shadersweep=1`) juega 203 partidas automáticas con todos los personajes, escenarios y objetos. Durante el barrido se graban unas 2.800 "recetas" (shader más estado) en `recipes.bin`.
2. **Lista dentro del NRO.** `switch2/launcher/shader_seed.py` deduplica las recetas por SHA-1 y las empaqueta comprimidas en una cabecera que va dentro del NRO.
3. **Compilación al arrancar.**
   - El primer arranque compila todas las recetas detrás de la pantalla "Preparing graphics", con barra de progreso. Tarda 1–2 minutos y solo ocurre una vez.
   - Los arranques siguientes muestran "Loading graphics" unos 15 s, mientras se carga desde la SD lo ya compilado.
4. **Segundo nivel, en el driver.** NVK termina cada shader la primera vez que se dibuja con él, y eso provocaba un tirón en el "Ready… GO!". Lo mitigan así:
   - Calentando en segundo plano durante los menús, un poco cada fotograma y sin bajar de 60 fps.
   - El driver persiste su resultado en `sdmc:/config/ouncevk/shader-cache`.
5. **Versión del driver fijada.** BUILDING.md indica la versión exacta probada: ounce-devkit 20261117 y ouncevk-20261118 (Mesa 26.2.2).

## Nuestro estado (según el registro)

- **El 83 ya sigue el modelo de grabar en consola,** pero sin una lista inicial completa. El primer arranque preparó 8/8 entradas y el segundo 87/87, que son las grabadas durante el primero.
- **El productor de PC (T985) es la vía híbrida que aprobó el usuario el 29-nov (#714).** Estaba esperando un perfil compatible con el lector del 83 (versión 88/478). El auditor no ha encontrado su estado posterior.
- **El inventario offline (`docs/shader-inventory-20261125.md`)** cuenta 55.076 programas GCN en las cachés del juego, pero solo 100 aparecen referenciados en el replay. La traducción offline demuestra que el SPIR-V es válido, pero no conoce el estado de ejecución (formato de vértices, render targets, interpolación) que forma parte de la clave del pipeline.
- **Riesgo del productor de PC:** preparar miles de entradas cuyas claves no coinciden con las que pide la consola. Eso no evitaría los fallos de caché.

## Tareas propuestas

1. **Acumular las recetas grabadas en consola** (E2 o E4, barato).
   - Recoger de cada ejecución física las entradas que grabe la consola: el 83 y todos los NRO posteriores.
   - Deduplicarlas e incluirlas como lista inicial en el paquete de cada NRO nuevo, igual que hace `shader_seed.py`.
   - Hecho: el primer arranque de un NRO nuevo prepara la unión de todo lo grabado, sin rechazos ni fallos, y el recibo lista cuántas recetas hay y de qué ejecuciones vienen.
2. **Medir antes de ampliar el productor de PC.**
   - Que el runtime registre dos recuentos por ejecución: entradas preparadas que llegaron a usarse, y pipelines que hubo que compilar en caliente porque faltaban.
   - Hecho: un porcentaje de acierto para la lista grabada en consola y otro para la del productor de PC. Solo merece la pena seguir con T985 si su acierto aporta entradas que la consola no había grabado.
3. **Caché del driver.**
   - Comprobar que la caché de OunceVK/NVK se persiste en la SD entre arranques, y en qué ruta.
   - Hecho: segundo arranque con la caché del driver presente y menos tiempo de primera compilación, medido.
4. **Calentamiento en segundo plano (después de 1 a 3).** Crear durante los menús, poco a poco, los pipelines de la lista que aún no estén listos, sin bloquear fotogramas.
5. **Texto del cartel.** Sustituir "Preparación completa" por un texto que no dé a entender que están todos los shaders del juego. Por ejemplo, "Preparando gráficos (n/m)" en el primer arranque y "Cargando gráficos" en los siguientes.

## Prioridad

Esto reduce tirones y tiempos de primera aparición. No corrige el `DeviceLost` ni los ~30 fps del 104, que siguen siendo lo prioritario. Las tareas 1 y 2 son baratas y pueden ir en paralelo. Las 3 a 5 van detrás.

## Pista aparte para el `DeviceLost`

- **Melee** documenta qué versiones exactas de OunceVK y Mesa probó.
- **[SW2PS2](https://github.com/Rodpad/SW2PS2)** documenta que OunceVK, de la 20261118 a la 20261123.1, crasheaba tras 10–20 s de renderizado (al volver a hbmenu). Por eso enlaza la 20261117.1, que mide igual de rápida.

**Tarea, Investigador, solo lectura.** Identificar qué versión de OunceVK y Mesa contiene el driver enlazado en los NRO actuales (T1370 y anteriores) y si cae en ese rango. Si cae, proponer una prueba aislada del 104 enlazado con OunceVK 20261117.1, sin ningún otro cambio. El auditor no ha verificado qué versión usamos.

## Fuentes

- [melee-switch2-port](https://github.com/Prlxd/melee-switch2-port): README, sección "First launch: Preparing graphics"
- [BUILDING.md](https://github.com/Prlxd/melee-switch2-port/blob/main/BUILDING.md)
- [shader_seed.py](https://github.com/Prlxd/melee-switch2-port/blob/main/switch2/launcher/shader_seed.py)
- [prewarm_screen.py](https://github.com/Prlxd/melee-switch2-port/blob/main/switch2/launcher/prewarm_screen.py)
- [SW2PS2](https://github.com/Rodpad/SW2PS2): versiones de OunceVK
