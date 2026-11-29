"""Verify unchanged E1 probe composition and deliver standalone review candidate."""
from pathlib import Path
import hashlib,json,struct,subprocess,shutil
R=Path(__file__).resolve().parents[2];P=Path('/mnt/v/masseffect/me1-sw2/out/t1111/c152a357');O=R/'out/t1117';D=Path('/mnt/v/masseffect/me1-sw2/out/t1117')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=json.loads((P/'receipt.json').read_text());assert receipt['commit']=='c152a3576a01bffaadc16b0032b296dfb0763730'
assert all(sha(P/n)==h for n,h in receipt['artifacts'].items())
build=json.loads((P/'build.json').read_text());inputs=build['source_inputs'];assert all(sha(P/'sources'/Path(n).name)==h for n,h in inputs.items())
assert hashlib.sha256(b''.join((P/'sources'/Path(n).name).read_bytes() for n in sorted(inputs))).hexdigest()==build['source_id']
assert not subprocess.check_output(['git','diff','12e678ae','--','runtime','renderer'],cwd=R)
a=json.loads((O/'isa.json').read_text());assert not a['prohibited'] and not a['observed_sme_sve']
assert 'RESULT: PASS' in (O/'compose.log').read_text()
main=(P/'sources/main.cpp').read_text();assert 't1111_probe_run("romfs:/t1111",directory,600)' in main and 'sdmc:/me1/probes/t1111-run-%05u' in main
assert 'fflush(f);fsync(fileno(f));fclose(f);' in main and 'romfsExit();return result;' in main
assert build['source_id'].encode() in (O/'t1111.elf').read_bytes()
# Read the NRO assets and ROMFS tables independently of elf2nro.
nro=(O/'t1111.nro').read_bytes();image=struct.unpack_from('<I',nro,0x18)[0];assert nro[image:image+4]==b'ASET'
ro,rs=struct.unpack_from('<QQ',nro,image+40);rom=nro[image+ro:image+ro+rs];assert len(rom)==rs
h=struct.unpack_from('<10Q',rom);assert h[0]==80
_,dho,dhs,dmo,dms,fho,fhs,fmo,fms,fdo=h
# ROMFS has root plus t1111 directory; every file must belong to that exact directory.
dirs={};at=0
while at<dms:
 parent,sibling,child,file,chain,n=struct.unpack_from('<6I',rom,dmo+at);name=rom[dmo+at+24:dmo+at+24+n].decode();dirs[at]=(parent,name);at+=(24+n+3)&~3
assert dirs[0][1]==''
embedded={};at=0
while at<fms:
 parent,sibling,offset,size,chain,n=struct.unpack_from('<IIQQII',rom,fmo+at);name=rom[fmo+at+32:fmo+at+32+n].decode();assert dirs[parent][1]=='t1111' and dirs[parent][0]==0
 data=rom[fdo+offset:fdo+offset+size];assert len(data)==size;embedded[name]=hashlib.sha256(data).hexdigest();at+=(32+n+3)&~3
fixtures=json.loads((P/'data-manifest.json').read_text());expected={x['name']:x['sha256'] for x in fixtures['files']};assert len(expected)==65 and embedded==expected
assert embedded=={f.name:sha(f) for f in (P/'romfs/t1111').iterdir()}
for platform in ['qemu','thor']:
 for base in ['tests','switch-kernel-tests']:
  x=json.loads((P/base/(platform+'-validation.json')).read_text());assert x['status']=='PASS' and x['states']==32 and x['mutations']==4096 and x['coverage']=='186/186'
D.mkdir(exist_ok=False)
for src,name in [(O/'t1111.nro','probe-cpp-core.nro'),(O/'t1111.elf','probe-cpp-core.elf'),(O/'t1111.map','probe-cpp-core.map'),(O/'t1111.nacp','probe-cpp-core.nacp'),(O/'compose.log','check_nro-and-compose.log'),(O/'compose.json','compose.json'),(O/'isa.json','isa.json')]:shutil.copyfile(src,D/name)
# Preserve the complete accepted input receipt including adapters, tests and captured data off Git.
shutil.copytree(P,D/'inputs')
identity=dict(task='T1117 (sonda nucleo C++)',integration_base='12e678ae7a84978b254079e4f7bd854ce51808d6',composition_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),input_commit=receipt['commit'],source_id=build['source_id'],NRO_build_id=nro[0x40:0x60].hex(),NRO_sha256=sha(D/'probe-cpp-core.nro'),NRO_bytes=len(nro),input_receipt_sha256=sha(P/'receipt.json'),exact_switch_archive_sha256=sha(P/'switch/libt1111_probe.a'),exact_main_object_sha256=sha(P/'switch/main.o'),ROMFS_files=embedded,soak_seconds=600,SD_folder='sdmc:/me1/probes/t1111-run-NNNNN',physical=False,FTP=False,production_runtime_changed=False,ISA='PASS no prohibited or SME/SVE observations',QEMU_Thor='E1 evidence reused unchanged; no repeated runs')
(D/'manifest.json').write_text(json.dumps(identity,indent=2)+'\n')
(D/'guide.txt').write_text("""T1117 (sonda nucleo C++). Ejecutable exacto probe-cpp-core.nro, titulo ME1 C++ probe T1111. Sonda independiente: no arranca el juego ni mide FPS o mejora global. No modifica el runtime de produccion. Sin FTP; pendiente revision unica del candidato completo.
Tras revision, E4 coloca el NRO en /switch/probe-cpp-core.nro y lo ejecuta con memoria de aplicacion completa, SD montada y escribible. No necesita datos de juego externos: 65 archivos exactos estan incorporados en ROMFS; no copiar inputs a SD. El codigo reserva dos arenas de 1500692480 bytes, unos 2,80 GiB en total, mas estructuras y bibliotecas.
Duracion: verificaciones iniciales de 32 estados y 4096 mutaciones, ocho rondas locales y despues 600 segundos completos de soak. Diez minutos es el minimo del soak; el total sera mayor. Dejar terminar sin HOME/cierre forzado ni retirar SD. No hay menu o progreso visible garantizado: el journal esta en SD y la funcion main retorna automaticamente al finalizar.
Resultado esperado: carpeta nueva sdmc:/me1/probes/t1111-run-NNNNN (primer numero libre), con probe.log, 64 case-XX-arm64/cpp.bin, 64 case-XX-arm64/cpp.writes y RESULT-PASS.txt: 130 archivos. RESULT final PASS en probe.log debe indicar mutations=4096, covered=186/186, soak_requested=600 y soak_elapsed_ns>=600000000000. RESULT-FAIL.txt, carpeta parcial o falta del RESULT final no acreditan exito.
Guardar y cierre: journal con fflush/fsync por linea y fclose al terminar; cada salida y traza se escribe, sincroniza, cierra y relee para roundtrip; main escribe y sincroniza el marcador, cierra ROMFS y retorna. El host revisa ese camino, pero la durabilidad en SD y retorno de Horizon quedan pendientes de prueba fisica. No borrar una carpeta parcial: tambien es evidencia.
E4 recoge la carpeta SD COMPLETA despues de que la sonda retorne, conservando nombre y archivos; no bastan el marcador ni probe.log solos. Validar en PC: python3 inputs/sources/validate_results.py /ruta/recogida/t1111-run-NNNNN --physical --package inputs (desde esta entrega). Exigir salida status PASS y physical true. Guardar tambien stdout del validador junto a la recogida fuera de Git.
Identidad trazable: manifest.json enlaza SHA256 del NRO, build ID de cabecera, commit c152a357, source ID registrado en probe.log, biblioteca/adaptador exactos y hashes del corpus. inputs conserva todos los artefactos y pruebas de E1. check_nro e ISA PASS; QEMU/Thor de E1 reutilizados sin duplicar. La comparacion es del nucleo aislado con adaptador, no del tiempo del juego.
""")
files={str(f.relative_to(D)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in D.rglob('*') if f.is_file()}
(D/'delivery.json').write_text(json.dumps(dict(identity=identity,files=files),indent=2)+'\n');(D/'SHA256SUMS').write_text(''.join(v['sha256']+'  '+k+'\n' for k,v in files.items()));subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=D,check=True)
print('PASS',len(nro),identity['NRO_sha256'],'65 embedded fixtures; exact E1 archive/main; 600s retained')
