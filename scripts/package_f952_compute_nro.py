"""Stage a reviewed-local compute NRO package; never contact FTP or run a GPU test."""
from pathlib import Path
import argparse,hashlib,json,shutil,subprocess,re
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);a=p.parse_args();r=Path(__file__).resolve().parents[1];b=a.build.resolve();assert r/'out' in b.parents
static=(b/'static.txt').read_text();assert 'RESULT: PASS' in static,'NRO/ELF static gate missing'
nm=subprocess.run(['C:/Program Files/LLVM/bin/llvm-nm.exe','--demangle','--defined-only',str(b/'ME1-CACHE-F952-patched.elf')],capture_output=True,text=True);nm.check_returncode();(b/'native-symbols.txt').write_text(nm.stdout)
required=['Shader::TranslateProgram(','Shader::Backend::SPIRV::EmitSPIRV(','Vulkan::Rasterizer::DispatchDirect(','Vulkan::PipelineCache::GetComputePipeline(','VideoCore::BufferCache::ObtainBuffer(','AmdGpu::Liverpool::ProcessGraphics(']
assert all(name in nm.stdout for name in required),'native shader/cache route symbol missing'
assert 'Xbyak::CodeGenerator' not in nm.stdout,'x86 SRT JIT leaked into native closure'
result=json.loads((b/'results.json').read_text());assert all(x['exit']==0 for x in result['compile_units']);assert result['guest_translation_on_ARM64'] and not result['switch_executed']
# The actual link command is persisted independently of later check/pack commands.
actual_link=json.loads((b/'link-command.json').read_text())
assert result['link_command']==actual_link,'link report must match authoritative command before review/package'
review_path=b/'review/provenance.json';review=json.loads(review_path.read_text())
assert review['build_id']==result['build_id'] and not review['switch_executed']
assert all(x['passed'] for x in review['static_controls'])
review_nro=next(x for x in review['files'] if Path(x['path']).name=='ME1-CACHE-F952.nro')
assert review_nro['sha256']==hashlib.sha256((b/'ME1-CACHE-F952.nro').read_bytes()).hexdigest()
program=r/'out/e3-cache-inputs-original-metadata/ME1-CACHE-F952-program.bin';request=Path('V:/masseffect/me1-sw2/out/f32-frontier-final/seq96-request-0.me1req');resources=r/'out/e3-gcn-nro-final-v4/ME1-GCN-F952-resources.bin'
expected={program:'327f62e9bdf01aa507d248a24b1244a27dac62ffd9e2ebe5324dcaadfab94cee',request:'7a9bca98b2e096dc4a65fd576d7d2e1c08f04ac0b00156344ba894825d10e60a',resources:'4ac6b582f179ae76cc314e8296fe2d855cd437bf70b1d612663ab0e83a82e769'}
for src,sha in expected.items():assert hashlib.sha256(src.read_bytes()).hexdigest()==sha
for src,name in [(program,'ME1-CACHE-F952-program.bin'),(request,'ME1-CACHE-F952-request.me1req'),(resources,'ME1-GCN-F952-resources.bin')]:
 dst=b/name;shutil.copyfile(src,dst);assert dst.read_bytes()==src.read_bytes()
files=[b/'ME1-CACHE-F952.nro',b/'ME1-CACHE-F952-program.bin',b/'ME1-CACHE-F952-request.me1req',b/'ME1-GCN-F952-resources.bin'];rows=[]
for src in files:
 destination='sdmc:/switch/ME1-CACHE-F952/ME1-CACHE-F952.nro' if src.suffix=='.nro' else 'sdmc:/'+src.name;rows.append(dict(path=str(src),destination=destination,bytes=src.stat().st_size,sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
meta=dict(review_manifest=dict(path=str(review_path),sha256=hashlib.sha256(review_path.read_bytes()).hexdigest()),ARM_functional_results='pending console execution; PC evidence is separate',static_controls=review['static_controls'],build_id=result['build_id'],switch_executed=False,uploaded=False,original_upstream='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',program_hash='0xd0b46c74',expected_counters=dict(dispatches=1,binds=1,obtains=3,compiles=1,writes=3),expected_output_bytes=8355840,expected_output_sha256='06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253',reports=['sdmc:/ME1-CACHE-F952.txt','sdmc:/ME1-CACHE-F952-driver.txt','sdmc:/ME1-CACHE-F952-output.bin','sdmc:/ME1-CACHE-F952-closed.txt'],scope='native ARM64 guest GCN translation through coherent upstream compute caches; static NRO only, pending execution/review',files=rows,linked_native_symbols=required,native_symbols_sha256=hashlib.sha256((b/'native-symbols.txt').read_bytes()).hexdigest())
(b/'SWITCH-TRIAL.md').write_text("""# Ensayo pendiente ME1-CACHE-F952

Solo paquete local; requiere revision antes de transferencia. No acredita ejecucion Switch.
Build ID: `"""+meta['build_id']+"""`.

Copiar NRO a sdmc:/switch/ME1-CACHE-F952/ME1-CACHE-F952.nro. Los tres datos se abren en raiz SD: ME1-CACHE-F952-program.bin, ME1-CACHE-F952-request.me1req y ME1-GCN-F952-resources.bin. Este ultimo es la fixture SHAKE v4 existente. SET_SH_REG/DISPATCH_DIRECT se reconstruyen en el banco, no se reproduce todo el flujo PM4. El SPIR-V v4 no se abre ni se necesita; no borrarlo. Preservar colisiones distintas antes de sustituir y verificar los cuatro SHA-256 leyendo de vuelta; nombres/rutas/hashes exactos en package-manifest.json.

Antes de lanzar conservar informes previos. Lanzar este NRO sin argumentos, usando el boot homebrew ya validado, sin consoleInit. Pantalla negra y cierre automatico son compatibles con su funcionamiento pero no bastan para aceptar.

Recuperar ME1-CACHE-F952.txt, ME1-CACHE-F952-driver.txt, ME1-CACHE-F952-output.bin y ME1-CACHE-F952-closed.txt de raiz SD. Un .closed.tmp sin .closed.txt es incompleto. Archivar sin modificar en out/console/e3-cache-read-<ID>/ con firmware y version OunceVK solo si se conocen; si no, unknown.

Exigir CACHE_RUN con ID de run, build correcto y host_arch ARM64; PROGRAM_PARAMS BinaryInfo_hash=0xd0b46c74, codigo64 B; subgrupo consultado real y soporte/request de64 registrados; cola seleccionada con compute. CACHE_CAPS debe registrar BDA/timeline/sync2 consultados y la peticion de subgrupo; el subgrupo efectivo dentro del shader aun no esta medido. Un CACHE_RESULT debe declarar8355840 bytes, dispatch1/binds1/obtains3/compiles1/writes3 y A/B igual. Recalcular SHA-256 del archivo output completo: 06884e7b2adcd5db6c8a6f7f9ebb2a66e10e5e59f116dc70800b72e511917253. Comparar tambien por bytes con fixture/preserved readback v4 sin volver a ejecutarlo.

Exigir CACHE_BACKEND_CLOSED, CACHE_PASS y fichero CACHE_CLOSE con mismo build/run y backend_closed=1, stdout_closed=1, stderr_closed=1. El marcador se publica tras cerrar los dos logs; el resultado final del desmontaje SD/retorno del proceso necesita observar el launcher y cualquier reporte de crash. No aceptar un marcador de otro run. VALIDATION enabled=0 no acredita ausencia de errores Vulkan. Guardar VMA allocations/block_bytes y tiempo observado como estadisticas del ensayo, no pico total ni memoria libre.

FAIL, fuente/destino sin Protect Read esperado, error driver, ID incorrecto, hash/tamano incorrecto, log truncado, falta de cierre o crash impiden aceptar. Los negativos de generacion/ELF/NRO no son negativos ARM funcionales; los desvios HLE/copia/clear aun carecen de shaders negativos ejecutados. Este banco solo acredita buffers compute, no coherencia general, CPU invalidation, GC, presion, draws, imagenes, renderer ni menu. Los datos son SHAKE, no imagen: no generar PNG ni hacer runs extra para capturas. F22 y CAPS permanecen intactos.
""",encoding='utf-8')
(b/'package-manifest.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps(meta,indent=2))
