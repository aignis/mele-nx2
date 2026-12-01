"""T1687: read-only inventory of retained 133 renderer and declared driver sources. Run in WSL."""
import hashlib,json,subprocess,zipfile,datetime
from pathlib import Path
OUT=Path('/mnt/v/masseffect/me1-sw2/out/coherent-frame-inventory'); OUT.mkdir(exist_ok=True)
BASE=Path('/mnt/v/masseffect/me1-sw2')
REPO='/home/icasula/e2-ouncevk-va-reserve-06d7dbd/src'
C='a904c24b81fa569a1bae34ac0b7b49ebbf47b295'
def sha(b): return hashlib.sha256(b).hexdigest()
def git(*args): return subprocess.check_output(['git','-C',REPO,*args])
r=json.loads((BASE/'out/128b-on133-driver-profile-prepared/receipt.json').read_text())
archives=[]
for name,want in r['effective_archives'].items():
 if any(s in name for s in ['libouncevk.a','libvulkan.a','libshadps4_videocore_sw2.a']):
  p=BASE/name; got=sha(p.read_bytes()); archives.append(dict(path=name,sha256=got,expected=want,match=got==want)); assert got==want
bindings=json.loads((BASE/'out/124-terminal-fixed/reference122-source-object-binding.json').read_text())
source_manifest=[]; snapshots={}
def source(label,p,expected=None):
 b=p.read_bytes(); snapshots[label]=b; h=sha(b)
 source_manifest.append(dict(label=label,path=str(p),sha256=h,expected=expected,match=None if expected is None else h==expected))
 if expected: assert h==expected
 return b.decode(errors='replace')
for f in ['buffer_cache.cpp','vk_rasterizer.cpp','texture_cache.cpp']:
 binding=next((x for x in bindings if x['source']==f),None)
 source('renderer/'+f,Path('/home/icasula/e2-t1404-merged/source')/f,binding['source_sha256'] if binding else None)
source('renderer/buffer.cpp',BASE/'out/124-terminal-gpu-fixed/source/buffer.cpp')
source('renderer/t8_dirty_scanner.h',Path('/home/icasula/e2-t1404-merged/source/t8_dirty_scanner.h'))
source('allocator/vk_mem_alloc.h',Path('/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include/vk_mem_alloc.h'))
source('renderer/fault_manager.cpp',Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree/src/video_core/buffer_cache/fault_manager.cpp'))
source('renderer/vk_presenter.cpp',Path('/home/icasula/e3-t964-graphics72-import/out/t964/tree/src/video_core/renderer_vulkan/vk_presenter.cpp'))
files=git('ls-tree','-r','--name-only',C,'--','src/nouveau/vulkan').decode().splitlines()
selected=[f for f in files if f.endswith(('.c','.h')) and (f.startswith('src/nouveau/vulkan/nvkmd/nvgpu/') or Path(f).name in ['nvk_physical_device.c','nvk_device_memory.c','nvk_query_pool.c','nvk_descriptor_set.c','nvk_descriptor_table.c','nvk_mem_arena.c','nvkmd.c','nvk_mem_stream.c','nvk_heap.c','nvk_host_copy.c','nvk_wsi.c'])]
for f in selected:
 b=git('show',C+':'+f); snapshots['driver/'+f]=b
 source_manifest.append(dict(label='driver/'+f,path=f,commit=C,sha256=sha(b)))
# Preserve exact inspectable inputs and numbered search evidence without modifying producer trees.
with zipfile.ZipFile(OUT/'sources.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f,b in snapshots.items(): z.writestr(f,b)
patterns=['hostAccessRandom','hostAccessSequentialWrite','outPreferredFlags','outNotPreferredFlags','HOST_COHERENT','HOST_CACHED','CPU_CACHED','CPU_UNCACHED','OnUploadStaged','XXH3_64bits(staging','memcpy','memmove','mapped_data','nvk_sync_queries','dcache','backing_mode','mode = 1','mode = 2']
evidence=[]
for f,b in snapshots.items():
 hits=[{'line':i,'text':l.strip()} for i,l in enumerate(b.decode(errors='replace').splitlines(),1) if any(p in l for p in patterns)]
 if hits: evidence.append(dict(source=f,hits=hits))
(OUT/'evidence.json').write_text(json.dumps(evidence,indent=2))
# Extract archive members in memory and compare inherited identities; no rebuilding.
a=BASE/'out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a'
member_checks=[]
gpu_receipt=json.loads((BASE/'out/124-terminal-fixed/candidate-inputs/gpu/receipt.json').read_text())
for obj in gpu_receipt['objects']:
 if obj['member'].endswith('buffer.cpp.o'):
  ob=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(a),obj['member']]); got=sha(ob); assert got==obj['sha256']
  member_checks.append(dict(member=obj['member'],sha256=got,t1451_expected=obj['sha256'],match=True))
for x in bindings:
 if x['source'] in ['buffer_cache.cpp','vk_rasterizer.cpp','texture_cache.cpp']:
  b=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(a),x['member']]); h=sha(b)
  member_checks.append(dict(member=x['member'],sha256=h,reference122_sha256=x['object_sha256'],match=h==x['object_sha256']))
findings=[
 dict(id='upload_hash',allocation='staging_buffer and temporary Upload fallback',evidence=['renderer/buffer.cpp:57-83,100-112,179-185','renderer/buffer_cache.cpp:906-949','renderer/t8_dirty_scanner.h:280-298'],cpu_access='CPU writes guest bytes, then XXH3 reads complete known pages from staging; shadow hash is updated in ordinary CPU memory',frequency='conditional on upload copies and KNOWN dirty-scanner pages; not measured per frame',selection='VMA AUTO_PREFER_HOST, sequential-write mapped, coherent preferred; cached not required. Coherent-only native type maps to uncached segment. Actual allocation type at runtime not recorded.',sync='StreamBuffer Commit flushes noncoherent writes after hashing. Temporary Upload fallback has no explicit flush in inspected UploadCopies.',candidate=True),
 dict(id='buffer_download',allocation='download_buffer MemoryUsage::Download',evidence=['renderer/buffer_cache.cpp:168-206','renderer/buffer.cpp:340-348'],cpu_access='TryWriteBacking reads GPU-written download bytes to guest backing',frequency='conditional GPU-modified ranges, not proven every frame',selection='VMA vk_mem_alloc.h:4065-4089 adds HOST_CACHED preference for RANDOM and disfavors it for SEQUENTIAL_WRITE; Download still also prefers HOST_COHERENT through buffer.cpp. These competing preferences do not force cached; coherent is preferred, not required. Must inspect allocation properties before calling uncached.',sync='Commit invalidates BEFORE copyBuffer. Finish or deferred callback establishes completion but no later invalidate at read site. Cached conversion needs post-completion invalidate.',candidate='conditional after selected type and synchronization audit'),
 dict(id='image_download',allocation='shared Download stream',evidence=['renderer/texture_cache.cpp:84-125'],cpu_access='TryWriteBacking reads image copy staging',frequency='GpuModified images only',selection='same Download selection',sync='Commit before GPU copy; sync Finish or deferred priority callback; needs invalidate after completion and pin slice through callback',candidate='conditional'),
 dict(id='gds_download',allocation='temporary Download Buffer',evidence=['renderer/vk_rasterizer.cpp:1257-1284'],cpu_access='memcpy reads 4 bytes after aligned GPU copy',frequency='conditional GDS read command',selection='Download random-access VMA, type unmeasured',sync='transfer-to-host barrier, Finish, explicit vmaInvalidateAllocation before memcpy; temporary buffer lives through read',candidate=False),
 dict(id='fault_and_screenshot',allocation='FaultManager Download and screenshot Download',evidence=['renderer/fault_manager.cpp:80-88,157-180','renderer/vk_presenter.cpp:287-315'],cpu_access='fault count and ranges loads; screenshot memcpy or channel reads',frequency='conditional; effective 133 source/object correspondence not established for these inherited units',selection='Download',sync='must audit post-GPU invalidate and all fault reset writes before any cached migration',candidate=False),
 dict(id='driver_descriptor_copy',allocation='descriptor pool mapped internal memory',evidence=['driver/src/nouveau/vulkan/nvk_descriptor_set.c:512-552,743','driver/src/nouveau/vulkan/nvkmd/nvgpu/nvkmd_nvgpu_native_pdev.c:163-192'],cpu_access='desc_ubo_data pointer supplies write_desc memcpy source for CopyDescriptorSet; dynamic_buffers copy is CPU heap, separate',frequency='only descriptorCopyCount > 0; renderer invocation not established',selection='internal mapped allocations route to uncached segment unless CPU_CACHED explicitly set; these are NVKMD allocations, not VkMemoryType allocations',sync='application host synchronization and descriptor lifetime apply; do not globally cache internal arenas without dirty flush coverage',candidate=False),
 dict(id='driver_query_read',allocation='query pool NVKMD_MEM_GART | GPU_UNCACHED mapped RDWR',evidence=['driver/src/nouveau/vulkan/nvk_query_pool.c:168-174,875-980'],cpu_access='atomic availability polls and timestamp/value loads',frequency='query retrieval only; renderer use not established',selection='native mapped internal path selects uncached',sync='nvk_sync_queries_from_gpu before result reads and wait polls; layout-specific synchronization must be preserved',candidate=False),
 dict(id='rmw',allocation='all inspected paths',cpu_access='No bulk CPU read-modify-write on coherent staging bytes established. XXH staging read updates separate shadow entry; query reset is write-only. No claim that all driver RMW is absent.',candidate=False)
]
result=dict(task='T1687 (inventario de lecturas CPU)',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='STATIC_INVENTORY_PARTIAL_RUNTIME_UNMEASURED',reference_receipt='out/128b-on133-driver-profile-prepared/receipt.json',base_nro=r['base_nro'],driver_repository=REPO,driver_commit=C,archives=archives,member_identity_checks=member_checks,sources=source_manifest,findings=findings,coverage=dict(driver_sources=len(selected),driver_scope='NVK memory selection, native nvgpu backend, descriptor copies, query reads, host copies and WSI sources retained; no exhaustive control-flow or proprietary Horizon/libounce implementation audit',renderer_scope='effective Buffer source from T1451; BufferCache and Rasterizer hashes matched retained 122 binding and member identity; TextureCache also matched retained source hash and member identity; fault/presenter inherited comparison only',runtime='No frame counters, memory-type dump, physical console or CPU cache measurement. Conditional code path reachability does not prove execution per frame.',source_object='Inherited objects do not gain compiler-generated source provenance from this inventory. Archive identity is verified separately.'),proposal=dict(base='133 exact',scope='isolated subsequent incremental candidate only; no code or binary changed here',primary='For Upload staging that is CPU-hashed, use existing CPU-cached HOST_ACCESS_RANDOM path with HOST_CACHED required and HOST_VISIBLE required, coherent not preferred. Keep Stream and DeviceLocal unchanged.',requirements=['Verify memoryTypeBits allows native readback cached type; log actual flags and selected type. Fail closed or retain reference if unsupported.','Use vmaFlushAllocation after final CPU write/hash and before GPU consumption; add flush for temporary Upload fallback. Align isolated allocations/ring ownership to nonCoherentAtomSize.','Preserve Candidate115 generation pinning, watch seals, retirement and temporary buffer lifetime until GPU completion.','Do not change Download globally until invalidation occurs after GPU completion immediately before each read; deferred operations must own slice until CPU copy finishes.','Do not change internal descriptor/query heaps in same candidate. Existing native cached readback mode 1 calls dc civac + dsb sy for flush/invalidate.','Measure upload bytes hashed and chosen allocation types per frame before attributing cost or speedup.']))
(OUT/'inventory.json').write_text(json.dumps(result,indent=2))
(OUT/'conclusion.txt').write_text('T1687 (inventario de lecturas CPU). Entrega: out/coherent-frame-inventory/inventory.json\nHay lecturas CPU concretas: hash XXH3 de staging Upload, descargas de buffers e imagenes, GDS; driver: copias de descriptors y resultados de queries condicionales. No se acredita frecuencia por frame ni coste fisico.\nHOST_COHERENT no implica ausencia de cache por si solo: en este driver nativo la tabla coherent-only se conecta a backing mode 2 uncached; HOST_CACHED no coherente se conecta a readback mode 1 y dc civac + dsb sy. Download usa HOST_ACCESS_RANDOM y puede seleccionar cached ya; faltan tipos efectivos de cada reserva en consola.\nCandidata prioritaria aislada sobre 133: Upload leido por dirty scanner a la ruta cached existente, flush del ring y fallback temporal antes de uso GPU, conservar pinning y retiro. No cambiar todas las descargas: el invalidate de Commit precede a la copia GPU; exigir invalidate posterior a finalizacion antes de leer y lifetime de callback.\nNo se identifica RMW masivo sobre bytes staging: el hash actualiza metadatos separados. Driver interno tiene lecturas condicionales, no cobertura exhaustiva ni prueba de llamadas renderer. Fuentes exactas, hashes y evidencias en sources.zip y evidence.json; limites y vinculacion heredada en inventory.json.\nSin compilacion, cambios A/B, NRO, FTP o prueba fisica.\n')
print(json.dumps(dict(output=str(OUT),archives=archives,members=member_checks,driver_sources=len(selected))))
