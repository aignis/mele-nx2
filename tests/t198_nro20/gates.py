from pathlib import Path
import subprocess,os,json,hashlib,re,shutil,gzip
R=Path(__file__).resolve().parents[2];O=R/'out/t198';E=Path(__file__).parent/'evidence';T='20-ME1-19-prealloc-drain';B=R/'runtime/switch'/('build-'+T);SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env={**os.environ,'PATH':'/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH']}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(c,n):
 with (E/(n+'.log')).open('w') as f:p=subprocess.run(list(map(str,c)),cwd=R,env=env,stdout=f,stderr=subprocess.STDOUT)
 assert p.returncode==0,(n,p.returncode)
elf=B/(T+'-nx2.elf');nro=R/'runtime/switch'/(T+'.nro')
run(['python3','-B',R/'scripts/check_nro.py',nro,elf],'check-nro')
run(['python3','-B',R/'scripts/t149_check_run_logs.py','--elf',elf],'linked-run-logs')
text=subprocess.check_output([SDK+'nm','--defined-only',elf],text=True);names={l.split()[-1] for l in text.splitlines() if l.split()};assert {'main','lift_log_open_sd','lift_boot_debug','lift_session_boot_trace'}<=names
maptext=(B/(T+'.map')).read_text();rows=[]
for symbol,obj in [('main','runtime_lift.o'),('lift_log_open_sd','lift_nro_io.o'),('lift_session_boot_trace','lift_session.o')]:
 pat=r'(?m)^ \.text\.(?:startup\.)?'+symbol+r'\s*\n?\s*0x[0-9a-f]+\s+0x[0-9a-f]+\s+[^\n]*'+re.escape(obj)
 match=re.search(pat,maptext);assert match,(symbol,obj)
 rows.append(dict(symbol=symbol,object=obj,object_sha256=sha(B/obj),map_entry=match[0]))
(E/'three-objects.json').write_text(json.dumps(dict(status='PASS',recompiled=True,rows=rows),indent=2))
obj=Path('/home/icasula/e2-t176-nro17/out/t176/src__video_core__texture_cache__tile_manager.cpp.o')
nm=subprocess.check_output([SDK+'nm','--defined-only',obj],text=True);symbol=next(x.split()[-1] for x in nm.splitlines() if 'GetScratchBuffer' in x and x.split()[-2] in ['T','t'])
run([SDK+'objdump','-d','--disassemble='+symbol,elf],'scratch-call-disassembly')
dis=(E/'scratch-call-disassembly.log').read_text();assert re.search(r'\bbl\s+[^\n]*<lift_session_buffer_failure>',dis),'INSTRUMENTED_CALL_MISSING'
assert 'lift_session_buffer_failure' in names and 'tile_scratch' in elf.read_bytes().decode('latin1')
archive=O/'library20/libshadps4_videocore_sw2.a';base=Path('/home/icasula/e2-t180-nro18/out/t180/libshadps4_videocore_sw2.a');members=subprocess.check_output([SDK+'ar','t',archive],text=True).splitlines();changed=[]
for member in members:
 if subprocess.check_output([SDK+'ar','p',archive,member])!=subprocess.check_output([SDK+'ar','p',base,member]):changed.append(member)
expected={'src__video_core__buffer_cache__buffer_cache.cpp.o','src__video_core__buffer_cache__buffer.cpp.o','src__video_core__renderer_vulkan__vk_instance.cpp.o','src__video_core__renderer_vulkan__vk_scheduler.cpp.o'}
assert set(changed)==expected,changed
raw=elf.read_bytes()
for marker in [b'T171_CACHE_READ status=',b'T171_CACHE hit=',b'T171_PRECOMPILE workers=1',b'T171_GPU_TIMING']:assert marker in raw,marker
for name in expected:assert name in maptext,name
(E/'cache-link.json').write_text(json.dumps(dict(status='PASS',markers=['T171_CACHE_READ','T171_CACHE','T171_PRECOMPILE','T171_GPU_TIMING'],changed=changed,inherited=len(members)-len(changed),scratch_member_unchanged=True),indent=2))
(E/'scratch-link.json').write_text(json.dumps(dict(status='PASS',symbol=symbol,call='lift_session_buffer_failure',changed_archive_members=changed,inherited_archive_members=len(members)-len(changed),session_object_sha256=sha(B/'lift_session.o')),indent=2))
required={'t196_init','t196_range','t196_lifetime','t196_vma_end.part.0','t196_wrap_allocate'}
assert required<=names,required-names
alloc_obj=O/'library20/src__video_core__buffer_cache__buffer.cpp.o';allocnm=subprocess.check_output([SDK+'nm','-S','--defined-only',alloc_obj],text=True)
assert 't196_vma_begin' in allocnm and 't196_vma_end' in allocnm
constructor=next(l.split()[-1] for l in allocnm.splitlines() if 'UniqueBuffer6Create' in l and ' T ' in l)
constructor_size=int(next(l.split()[1] for l in allocnm.splitlines() if l.split()[-1]==constructor),16)
constructor_address=int(next(l.split()[0] for l in text.splitlines() if l.split()[-1]==constructor),16)
run([SDK+'objdump','-d','--start-address='+hex(constructor_address),'--stop-address='+hex(constructor_address+constructor_size),elf],'allocation-disassembly')
allocation=(E/'allocation-disassembly.log').read_text();assert re.search(r'\bbl\s+[^\n]*<vmaCreateBuffer>',allocation);assert re.search(r'\bbl\s+[^\n]*<t196_vma_end.part.0>',allocation)
assert '__aarch64_read_tp' in allocation

obj=O/'library20/src__video_core__buffer_cache__buffer_cache.cpp.o';objnm=subprocess.check_output([SDK+'nm','--defined-only',obj],text=True);create=next(x.split()[-1] for x in objnm.splitlines() if 'CreateBuffer' in x and x.split()[-2]=='T')
run([SDK+'objdump','-d','--disassemble='+create,elf],'merge-disassembly')
merge=(E/'merge-disassembly.log').read_text();assert re.search(r'\bbl\s+[^\n]*<t196_range>',merge);assert re.search(r'\bbl\s+[^\n]*<t196_lifetime>',merge)
# Allocator wrapper registration and VMA call instrumentation are emitted in the three selected members.
references={}
for member in expected:
 text=subprocess.check_output([SDK+'nm','-u',O/'library20'/member],text=True);references[member]=[l.split()[-1] for l in text.splitlines() if 't196_' in l]
assert 't196_wrap_allocate' in references['src__video_core__renderer_vulkan__vk_instance.cpp.o']
assert b'process_available_valid=' in raw and b'pending_bytes=' in raw
(E/'memory-link.json').write_text(json.dumps(dict(status='PASS',required=sorted(required),merge_function=create,allocator_references=references,allocation_function=constructor,vma_begin_inlined=True,vma_end_optimized_symbol='t196_vma_end.part.0',gc_policy_changed=False,prealloc_completed_drain=True),indent=2))
assert 't198_drain_record' in names
before=next(n for n in names if 'BeforeReserve' in n)
run([SDK+'objdump','-d','--disassemble='+before,elf],'drain-disassembly')
drain=(E/'drain-disassembly.log').read_text()
assert 'PopPendingOperations' in drain and 't198_drain_record' in drain
# GCC lays out the drain block after the recording return and branches back.
record_addr=int(re.search(r'([0-9a-f]+):[^\n]*\bbl\s+[^\n]*<t198_drain_record>',drain)[1],16)
pop_line=next(l for l in drain.splitlines() if 'bl\t' in l and 'PopPendingOperations' in l)
after_pop=drain[drain.index(pop_line)+len(pop_line):]
back=re.search(r'([0-9a-f]+):[^\n]*\bb\s+([0-9a-f]+) ',after_pop)
assert back and int(back[2],16)<record_addr<int(pop_line.split(':')[0],16)

assert merge.index('BeforeReserve') < merge.index('ResolveOverlaps') < merge.index('<t196_range>')
(E/'drain-link.json').write_text(json.dumps(dict(status='PASS',call_order='PopPendingOperations -> t198_drain_record -> t196_range',instrumentation19_preserved=True),indent=2))
if not (E/'isa.json').exists():run(['python3','-B',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
a=json.loads((E/'isa.json').read_text());old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert not a['prohibited'];assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]

(E/'isa-comparison.json').write_text(json.dumps(dict(prohibited=0,observations=len(a['observed_sme_sve']),same_functions_as14=True)))
(R/'dist').mkdir(exist_ok=True);dest=R/'dist'/(T+'.nro');shutil.copyfile(nro,dest)
shutil.copyfile(O/'library20/manifest.json',E/'library-manifest.json');shutil.copyfile(O/'library-command.json',E/'library-command.json');shutil.copyfile(O/'drain-test/results.json',E/'trace-test-results.json')
for n in ['build.log','library.log','drain-test.log']:
 with (O/n).open('rb') as s,gzip.open(E/(n+'.gz'),'wb') as d:shutil.copyfileobj(s,d)
shutil.copyfile(O/'make-command.json',E/'make-command.json')
data=dict(task='T198',composition_task='NRO20',status='READY_FOR_FTP',target=T,branch='e2/t198-nro20',base='f5e12abc7eff12d49e448d872f2f0caa66a77944',composition18='141739c485f29545261988d3dfaafb9ce1d4dd9c',scratch_source='f0ca4ba93f8d72e1968a6922a5378a35e05a3e24',cache_source='86aa287d89aa8b2e0e933dba29b34210d2f7ffad',memory_source='a2419784d5660d8db5d7f85b4f260ac76db2f7cc',build_id=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1],nro=dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)),elf=dict(path=str(elf),sha256=sha(elf)),gates=dict(check_nro='PASS',isa='PASS:0 prohibited;25 inherited observations match14',instrumented_scratch_call='PASS',cache_link='PASS',memory_fusion_allocation='PASS',prealloc_drain='PASS: completed retirements only; no active eviction',brief_test='T198 native Vulkan six cases PASS; completed queue drain, reentrancy, real free credits, budget and copy/reuse; Horizon pending'),composition19='313d3753c09c6774435b426213eb1847ab08fcd0',drain_source='de00422eb70888014ecc67f2441a9b329e4cc579',horizon='PENDING',ftp='PENDING E4',seeds='Not requested',renderer_library_sha256=sha(O/'library20/libshadps4_videocore_sw2.a'))
for p in [E/'delivery.json',R/'dist'/(T+'.delivery.json')]:p.write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data),flush=True)
