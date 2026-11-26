from pathlib import Path
import subprocess,json,hashlib,re,os
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;E=T/'evidence';O=R/'out/t276';N='28-ME1-27-memory-attempts';B=R/'runtime/switch'/('build-'+N);elf=B/(N+'-nx2.elf');nro=R/'runtime/switch'/(N+'.nro');sdk='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(c,n):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True);out=p.stdout
 if n=='symbols':out='\n'.join(x for x in out.splitlines() if any(y in x for y in ['memory','__wrap_','_Znwm','_Znam','T276','t196_','t272_']))
 (E/(n+'.log')).write_text(out+p.stderr);assert p.returncode==0,(n,p.stderr[-1500:]);return p.stdout
lib=O/'library-final/libshadps4_videocore_sw2.a';m=json.loads((E/'library.json').read_text());assert sha(lib)==m['archive_sha256']
base=Path('/home/icasula/e2-t272-nro27/out/t272/library-final/libshadps4_videocore_sw2.a');ar=sdk+'ar';names=subprocess.check_output([ar,'t',str(base)],text=True).splitlines();assert subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()==names+['t276_vma_trace.o']
changed=[n for n in names if subprocess.check_output([ar,'p',str(lib),n])!=subprocess.check_output([ar,'p',str(base),n])];assert changed==m['changed_members']
assert not any('presenter' in n for n in names)
run(['python3',R/'scripts/check_nro.py',nro,elf],'check-nro');run(['python3',R/'scripts/t149_check_run_logs.py','--elf',elf],'run-link')
if not (E/'isa-elf.sha256').exists() or (E/'isa-elf.sha256').read_text()!=sha(elf):
 run(['python3',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa');(E/'isa-elf.sha256').write_text(sha(elf))
a=json.loads((E/'isa.json').read_text());assert not a['prohibited'] and len(a['observed_sme_sve'])==25
old=json.loads(Path('/home/icasula/e2-t272-nro27/tests/t272_nro27/evidence/isa.json').read_text());assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]
nm=run([sdk+'nm','--defined-only',elf],'symbols');raw=elf.read_bytes();symbols={x.split()[-1] for x in nm.splitlines() if len(x.split())>=3}
for x in ['lift_memory_begin_ex','lift_memory_end','lift_memory_note','lift_memory_platform_write','lift_memory_platform_init','lift_fast_heap_malloc','lift_heap_dispatch','lift_heap_malloc','t272_mark','t196_wrap_allocate','__wrap_malloc','__wrap_calloc','__wrap_realloc','__wrap_memalign','__wrap_aligned_alloc','__wrap__malloc_r','__wrap__calloc_r','__wrap__realloc_r','__wrap__memalign_r','__wrap_vmaCreateBuffer','__wrap_vmaCreateImage']:assert x in symbols,x
for x in [b'MEM schema=1',b'UniqueBuffer',b'UniqueImage',b'TileManager::GetScratchBuffer',b'CPU.TranslateProgram',b'CPU.EmitSPIRV',b'CPU.glslang',b'Vulkan.graphics_pipeline',b'Vulkan.compute_pipeline',b'Vulkan.shader_module',b'preopen_unobserved_calls_bytes',b'host_return_pointer_errno',b'memory_id=',b'M2.retry.existing_block',b'M2.skip.dedicated',b'not_device_oom']:assert x in raw,x
maptext=(B/(N+'.map')).read_text();assert str(lib) in maptext
for x in [*changed,'t276_vma_trace.o']:assert str(lib)+'('+x+')' in maptext
# Verify final calls: new uses the malloc wrapper; core allocators and the file writer are real linked code.
checks=['_Znwm','_Znam','__wrap_malloc','__wrap__malloc_r','__wrap_vmaCreateBuffer','lift_heap_malloc','lift_fast_heap_malloc','lift_heap_dispatch','lift_memory_begin_ex','lift_memory_note','lift_memory_platform_write','malloc_usable_size','_malloc_usable_size_r']
dis={}
for name in checks:
 if name in symbols:dis[name]=run([sdk+'objdump','-d','--disassemble='+name,elf],'code-'+name)
assert '_Znwm' in dis and ('__wrap_malloc' in dis['_Znwm'] or '__wrap__malloc_r' in dis['_Znwm'])
assert 'fsFileWrite' in dis['lift_memory_platform_write']
assert not any(re.search(r'\bbl\s+[^\n]*<'+x+r'>',dis['lift_memory_note']) for x in ['malloc','__wrap_malloc','snprintf','printf','fopen'])
# Include the emitter/helper itself in the no-allocation inspection.
emitters=[x for x in symbols if x.startswith('memory_emit')]
assert emitters
for i,name in enumerate(emitters):
 code=run([sdk+'objdump','-d','--disassemble='+name,elf],'memory-emitter'+str(i));assert not any('<'+x+'>' in code for x in ['__wrap_malloc','malloc','snprintf','printf','fopen'])
assert 'lift_heap_malloc' in dis['lift_fast_heap_malloc']
# Ensure every header used for the pinned renderer archive is still current.
for name,h in m['headers'].items():assert sha(R/'renderer/switch_videocore/diagnostics'/name)==h,name
(E/'unlinked-routes.json').write_text(json.dumps(dict(presenter_archive_member=False,host_oodle_symbols={x:x in symbols for x in ['ooz_malloc','ooz_free','me1_oodle_decompress_guest','me1_ooz_decompress']},guest_oodle='guest allocator and common GPU paths remain covered'),indent=2))
bank=json.loads((E/'bank.json').read_text());assert bank['status']=='PASS'
for name,h in bank['inputs'].items():assert sha(R/name)==h,name
build=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1]
(E/'validation.json').write_text(json.dumps(dict(status='PASS',build=build,library_sha256=sha(lib),changed_members=changed,added_members=m['added_members'],coverage='ELF verifies new->wrapped host allocator, guest normal/fast core, VMA wrappers, shader/dispatch strings, memory writer direct fsFileWrite; upstream presenter absent',writer='No malloc/stdio calls in linked formatter/emitter; direct preopened FS backend'),indent=2))
print('PASS NRO28 check_nro ISA library and final allocation routes')
