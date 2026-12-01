from pathlib import Path
import hashlib,json,shutil,subprocess
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/131-savedata-roundtrip'
recipe='''T1561 (guardado de ida y vuelta).
Entrega: V:/masseffect/me1-sw2/out/131-savedata-roundtrip/RECIPE.txt.
Banco HOST x86-64, proveedor out/126-savedata-stat/source (capa 129), sin consola ni NRO.
Resultado: escritura, enumeracion, parser, filtro y lectura directa de cuatro payloads
sinteticos acreditados en procesos distintos. Lector original completo para tres slots.
Bloqueo exacto del slot normal, conservado como regresion esperada; NO cierre universal.

REPRODUCCION
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/131-savedata-roundtrip/run.py
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/131-savedata-roundtrip/run.py --sanitize
wsl -d Ubuntu -- python3 /mnt/v/masseffect/me1-sw2/out/131-savedata-roundtrip/finalize.py
Fuentes versionadas: tests/candidate1561. Referencia del banco: tests/candidate1514,
out/126-real-profile-load/full-reader/RECIPE.txt. No se repiten sus pruebas de perfil.
Cada ejecucion crea synthetic-sd-* nuevo; sd-root.txt identifica el arbol vigente.
Los directorios anteriores son intentos anteriores, no el resultado vigente.
Proveedor, imagen e import-map se identifican con hashes en receipt.json.
El codigo guest es RX, con GOT enlazada; no hay instrucciones guest parcheadas.
Helpers de libc, UTF16, usuario y pthread heredados; nuevo strlcpy acotado y formato %04d.
Imports no cubiertos terminan con error; no se simula exito de filesystem.
ASan/UBSan/LSan cubren proveedor y helpers host, no instrucciones x86 originales.

CONSTRUCTOR, ESCRITURA Y PERSISTENCIA
Se ejecuta 0x1c5d310 desde entrada hasta ret, objeto sintetico cero salvo +0x20=42
 y +0x28=tipo 0..3, argumento FString vacio, salida FString del juego.
Salidas observadas: Save_0042, QuickSave, AutoSave, ChapterSave.
No se deduce una gramatica general de carreras ni un formato de partida real.
El banco crea M1.<salida> via Mount2 RW CREATE2, Open CREATE/TRUNC, Write de 257 bytes,
Close con fsync, SetParam completo de 1328 bytes, SaveIcon y Umount.
Cada payload tiene bytes deterministas y un byte inicial distinto por slot.
PSF generado por proveedor real/upstream PSF; icono reutilizado del snapshot real
(52866 bytes). Campos de metadata expresamente sinteticos y diferenciados:
SUBTITLE=SubtitleProbe_<salida>, DETAIL=SyntheticCareer_<salida>.
Se copia el perfil real existente como control de exclusion del filtro, sin reescribirlo.
Otro proceso inicializa el proveedor desde disco, sin memoria del escritor.
persisted-inventory.json analiza PSF fisico, verifica SUBTITLE, DETAIL y directorio,
compara icono byte a byte, payloads exactos y ausencia de marcador corrupted tras Umount.

ENUMERACION, PARSER Y FILTRO ORIGINALES
0x161f1e0 completo ejecuta Search con M1.%: cinco entradas, cuatro nuevas y perfil.
El bridge copia los arrays/nombres/parametros del proveedor, sin fabricar entradas.
HALLAZGO: el original usa parametro +0x100 (0x161f622/0x161f62d), que este proveedor
llena desde PSF DETAIL, NO SUBTITLE. La expectativa inicial directorio:SUBTITLE no
se confirma con esta capa; los marcadores diferentes prueban directorio:DETAIL.
Ejemplo: M1.Save_0042:SyntheticCareer_Save_0042.
0x1c5c810 completo recibe el listado real y crea cinco registros; comprobamos source,
texto y carrera en los cuatro sinteticos. La separacion por underscore la hace el juego.
0x1c590e0 completo llama al parser con array vacio; file manager de fixture enlaza
su slot virtual +0x78 directamente al enumerador ORIGINAL 0x161f1e0.
Esta es la unica interfaz virtual suministrada; no acredita un file manager UE3 vivo.
Filtro devuelve una carrera SyntheticCareer para cuatro slots; excluye el perfil.
No se presenta el ordinal del parser como numero de slot ni el tipo observado como
clasificacion correcta de todos los modos: AutoSave=2, los otros sinteticos=0.

LECTURA Y BLOQUEO EXACTO
Mount2 RO directo + Stat/Open/Read/Close/Umount verifica cuatro payloads distintos.
El banco ejecuta tambien 0x161fdd0 completo con TArray vacio de salida:
QuickSave.ps4sav, AutoSave.ps4sav y ChapterSave.ps4sav retornan 257 bytes exactos,
con preparacion, Stat, Open, Read, Close, desmontaje y cleanup originales.
Save_0042.ps4sav se transforma en directorio M1.Save@0042 por el helper original
0x1643830, sustitucion en 0x1643ad2..0x1643af4. El proveedor rechaza @ en component()
y Mount2 devuelve 0x809f0000; cero Stat/Open/Read del lector en esa rama.
El banco comprueba ese rechazo, SIN corregir nombres ni relajar el proveedor.
No afirmamos que el directorio M1.Save_0042 creado por el banco coincida con el que
crearia el escritor UE3: no se ejecuto el escritor original completo.
La escritura solicitada aqui es real por las APIs HLE, dirigida por el banco.
Siete Stat/Open/Read/Close (cuatro directos y tres originales), dos Search originales.
Locks/unlocks balanceados, recursion cero; cero temporales retenidos. Solo queda el
singleton global del allocator original de 8 bytes, igual que el banco anterior.

ALCANCE
No hay carrera jugable, deserializacion de mundo, instalacion UObject, traduccion
AArch64 ni prueba Horizon. El payload es sintetico y no se pasa a un consumidor de partida.
No se toca proveedor, runtime, NRO, consola, flags ni guardado real.
Dos hallazgos que requieren seguimiento separado: campo DETAIL frente a SUBTITLE
y traduccion de underscore a @ frente a validacion de nombres del proveedor.

RECOGIDA POSTERIOR, SOLO TRAS AVISO DE GUARDADO REAL TERMINADO
No se ejecuto FTP. Entregar a quien recoja usando exclusivamente tools/sw2_ftp:
1. Arbol SD completo /me1/savedata/, recursivo, todos los usuarios y slots, sin filtrar
   por los cuatro nombres sinteticos ni solo M1.GamerProfile. Incluye todos los payloads,
   sce_sys/param.sfo (PSF), sce_sys/icon0.png, markers corrupted y archivos temporales
   de metadata/renombrado si existen. Conservar rutas y nombres exactos, mayusculas,
   tamaños y SHA256 locales; no descartar carpetas o archivos desconocidos.
2. Arbol completo /me1/runs/<build efectivo>/<run del guardado>/ con todos sus
   subdirectorios, logs y recibos, no solo el log principal; incluir todos los runs
   involucrados si el guardado abarca varios. Usar identidad efectiva del 131, no asumir
   que etiqueta del directorio acredita payload. Conservar tambien su config/recibo.
3. Verificar tamaños o hashes de todo lo recogido; solo cuando la prueba termine,
   archivar el run verificado con RNFR/RNTO hacia /me1/runs-old/<build>/<run>.
   No mover ni modificar el arbol /me1/savedata/. No ejecutar esta recogida ahora:
   #759 solo autoriza FTP de entrega del 131 en este momento.
4. Comparar PSF/SUBTITLE/DETAIL, nombres reales de directorios, filenames/payloads y
   logs del guardado con estos dos bloqueos; despues repetir lector sobre copia integra.
   No reinterpretar perfil como partida ni normalizar @/_ al copiar.
'''
(O/'RECIPE.txt').write_text(recipe)
for n in ['run.py','prefix.c','roundtrip.inc','setup.c','finalize.py']:
 if H/n!=O/n:shutil.copy2(H/n,O/n)
base=P/'out/126-real-profile-load/full-reader'
for n in ['path-builder.dis','prepare.dis','reader.dis']:
 shutil.copy2(base/n,O/n)
ref=P/'out/126-savedata-stat/source'; hashes={str(f.relative_to(ref)):hashlib.sha256(f.read_bytes()).hexdigest() for f in ref.rglob('*') if f.is_file()}
receipt=dict(task='T1561 (guardado de ida y vuelta)',provider=str(ref),provider_sha256=hashes,image_sha256='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a',normal=json.loads((O/'results.json').read_text()),sanitized=json.loads((O/'sanitized/results.json').read_text()),blockers=['enumerator selects provider DETAIL rather than SUBTITLE','original Save_0042 reader asks M1.Save@0042 rejected 0x809f0000'],console=False,nro_modified=False)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2))
files=[f for f in O.rglob('*') if f.is_file() and f.name!='SHA256SUMS' and not any(x.startswith('synthetic-sd') for x in f.relative_to(O).parts)]
(O/'SHA256SUMS').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f.relative_to(O))+'\n' for f in sorted(files)))
print('T1561 package finalized; provider files',len(hashes),'artifact hashes',len(files))
