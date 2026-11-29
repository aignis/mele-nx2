from pathlib import Path
import json,hashlib,shutil,subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t1113-final';P=Path('/mnt/v/masseffect/me1-sw2/out/t1113')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
x=json.loads((O/'manifest.json').read_text());b=json.loads((R/'out/t1090-final/compiler-binding.json').read_text());assert b['build']==x['destination']['build'] and b['cache_identity']==x['destination']['identity'] and b['serializer_version']==478
assert (O/'package/profile.bin').read_bytes()==(R/'out/t1084/package/profile.bin').read_bytes()
P.mkdir(exist_ok=False);shutil.copytree(O/'package',P/'package');e=P/'evidence';e.mkdir()
for f in O.iterdir():
 if f.is_file() and (f.suffix in ['.json','.log','.cpp','.d']):shutil.copyfile(f,e/f.name)
shutil.copyfile(Path('/home/icasula/e3-t1110/out/verified/result.json'),e/'t1110-result.json')
shutil.copyfile(R/'out/t1090-final/compiler-binding.json',e/'compiler-binding.json')
(P/'guide.txt').write_text("""T1113 (paquete mixto PC 89). Paquete independiente: 60 claves (17 compute, 43 graficas), 85 metadatos PC, 85 SPIR-V PC y profile.bin: 231 archivos nativos, mas native.tsv y provenance.json. Las claves nativas son estado capturado; no se afirma produccion PC de claves. Las otras 27 claves graficas se excluyen por dependencias PC no cerradas. Listado exacto en evidence/manifest.json.
Destino unico: 89-shader-input-capture-ME1.nro, build 690311ac446140b803cb826b8bdc3dd9, base b1aba42c, 182030392 bytes, SHA256 bd5ab021eb67efcd8fffcc4fcf769b7b8c7a9083bc8139a101728e021b067b5e. Identidad 0d5ff204c743a3d380c3f993fa0eea670818de710aaf231f3ccfe5b1740320bd. No usar con 90/91 ni cambiar etiquetas o identidad. Sin cambio de NRO, sin FTP.
Tras revision unica: cerrar NRO y preservar fuera de la ruta activa el paquete previo, sin borrar; colocar solo el contenido completo de package en sdmc:/switch/me1-shader-package/. No mezclar con T1090 compute o T1102 consola, pues claves antiguas ocultarian las exclusiones de esta prueba. Conservar cache escribible, save, opciones, instrumentacion y politicas; registrar si la cache estaba caliente. Cache existente puede satisfacer claves excluidas; su ausencia debe mantener traduccion normal, nunca bloqueo.
Iniciar el 89 exacto. Exigir T235_PACKAGE accepted files=231; conservar log de preparacion anterior al guest, progreso y errores Vulkan. Verificar hits T235_PACKAGE y T235_SPECIALIZATION exact_hit cuando corresponda; ejemplo compute c_0x00000e9143e7b626.key. La aceptacion del indice solo valida el paquete, no su preparacion GPU.
Las 27 claves excluidas y variantes desconocidas conservan fallback de cache local o traduccion T235_TRANSLATE. El host verifica Select para cada clave excluida; no se exige que todas aparezcan en una ruta de juego ni se promete ausencia de compilaciones.
Permanecer diez minutos en la primera escena, guardar el run completo con telemetria y logs, despues continuar la ruta prevista y registrar cuelgues o DeviceLost. No atribuir mejoras de tiempos sin comparacion equivalente. Si falla, preservar evidencia y restaurar el paquete anterior con el proceso cerrado.
Validacion host: consumidor efectivo89 Open/Select/Read, perfil e identidad exactos, claves nativas intactas, referencias cerradas, layouts y campos consumidos equivalentes segun e991053b, 145 roundtrips478 estrictos individuales (60 claves y 85 metas); SPIR-V Vulkan1.3 reutilizado de bb324005 comprobando hashes. Los bytes inactivos historicos pueden diferir; cada salida conserva su roundtrip binario completo. No es cobertura total ni prueba de estabilidad fisica; preparacion GPU y diez minutos en consola pendientes.
Repetir: python3 tests/t1113/package.py /ruta/absoluta/nueva. Paquetes y corpus previos intactos. Procedencia, captura y SHA256 de cada archivo nativo en package/provenance.json y evidence/manifest.json.
""")
files={str(f.relative_to(P)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in P.rglob('*') if f.is_file()}
(P/'delivery.json').write_text(json.dumps(dict(task='T1113 (paquete mixto PC 89)',commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),files=files,physical_test=False,FTP=False),indent=2))
(P/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=P,check=True);print('PASS delivery',len(files),'files')
