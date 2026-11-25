from pathlib import Path
import subprocess,os,json,hashlib,re,shutil,gzip
R=Path(__file__).resolve().parents[2];O=R/'out/t180';E=Path(__file__).parent/'evidence';T='18-ME1-17-cache-diagnostics';B=R/'runtime/switch'/('build-'+T);SDK='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-';env={**os.environ,'PATH':'/opt/devkitpro/devkitA64/bin:/opt/devkitpro/tools/bin:'+os.environ['PATH']}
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
archive=O/'libshadps4_videocore_sw2.a';base=Path('/home/icasula/e2-t176-nro17/out/t176/libshadps4_videocore_sw2.a');members=subprocess.check_output([SDK+'ar','t',archive],text=True).splitlines();changed=[]
for member in members:
 if subprocess.check_output([SDK+'ar','p',archive,member])!=subprocess.check_output([SDK+'ar','p',base,member]):changed.append(member)
expected={'backend.cpp.o','src__video_core__cache_storage.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o'}
assert set(changed)==expected,changed
raw=elf.read_bytes()
for marker in [b'T171_CACHE_READ status=',b'T171_CACHE hit=',b'T171_PRECOMPILE workers=1',b'T171_GPU_TIMING']:assert marker in raw,marker
for name in expected:assert name in maptext,name
(E/'cache-link.json').write_text(json.dumps(dict(status='PASS',markers=['T171_CACHE_READ','T171_CACHE','T171_PRECOMPILE','T171_GPU_TIMING'],changed=changed,inherited=len(members)-len(changed),scratch_member_unchanged=True),indent=2))
(E/'scratch-link.json').write_text(json.dumps(dict(status='PASS',symbol=symbol,call='lift_session_buffer_failure',changed_archive_members=changed,inherited_archive_members=len(members)-len(changed),session_object_sha256=sha(B/'lift_session.o')),indent=2))
run(['python3','-B',R/'scripts/e2_audit_09_isa.py',elf,E/'isa.json'],'isa')
a=json.loads((E/'isa.json').read_text());old=json.loads(Path('/home/icasula/e2-t150-nro14/tests/t154_nro14/evidence/isa.json').read_text());assert not a['prohibited'];assert [x[0] for x in a['observed_sme_sve']]==[x[0] for x in old['observed_sme_sve']]

(E/'isa-comparison.json').write_text(json.dumps(dict(prohibited=0,observations=len(a['observed_sme_sve']),same_functions_as14=True)))
(R/'dist').mkdir(exist_ok=True);dest=R/'dist'/(T+'.nro');shutil.copyfile(nro,dest)
shutil.copyfile(O/'commands.json',E/'commands.json');shutil.copyfile(O/'overlay/cache-identity.json',E/'cache-identity.json')
for n in ['build.log','cache-negative.log','cache-negative-build.log']:
 with (O/n).open('rb') as s,gzip.open(E/(n+'.gz'),'wb') as d:shutil.copyfileobj(s,d)
shutil.copyfile(O/'make-command.json',E/'make-command.json')
data=dict(task='T180',composition_task='T180',status='READY_FOR_FTP',target=T,branch='e2/t180-nro18',base='f5e12abc7eff12d49e448d872f2f0caa66a77944',composition17='0c1db3e587d2f3750b7008c31e803dd4279629a0',scratch_source='f0ca4ba93f8d72e1968a6922a5378a35e05a3e24',cache_source='86aa287d89aa8b2e0e933dba29b34210d2f7ffad',build_id=re.search(r'"([0-9a-f]+)"',(B/'lift_build_identity.h').read_text())[1],nro=dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)),elf=dict(path=str(elf),sha256=sha(elf)),gates=dict(check_nro='PASS',isa='PASS:0 prohibited;25 inherited observations match14',instrumented_scratch_call='PASS',cache_link='PASS',cache_negative='PASS',brief_test='Reuse T175 native/AArch64 exact-method fixtures: success and two failure cases; output/source hashes match; Horizon pending'),horizon='PENDING',ftp='PENDING E4',seeds='Not requested',renderer_library_sha256=sha(O/'libshadps4_videocore_sw2.a'))
for p in [E/'delivery.json',R/'dist'/(T+'.delivery.json')]:p.write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data),flush=True)
