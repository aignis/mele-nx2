#!/usr/bin/env python3
"""T7 verify exact instrumented artifact; preserve 10 and prepare review delivery."""
import hashlib,json,re,shutil,struct,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[1];out=r/'out/t7';name='10b-ME1-videocore-compute-diagnostic';abi=out/'abi';lib=out/'library'
nro=r/'dist'/(name+'.nro');elf=r/'runtime/switch'/('build-'+name)/(name+'-nx2.elf')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,data):(out/name).write_text(json.dumps(data,indent=2)+'\n')
manifest=json.loads((r/'dist'/(name+'.build.json')).read_text());closed=json.loads((abi/'final-verification.json').read_text())
assert closed['status']=='FINAL_ABI_INPUTS_VERIFIED' and closed['build_id']==manifest['build_id']
assert manifest['nro']['sha256']==sha(nro)==closed['nro']['sha256']
assert manifest['elf']['sha256']==sha(elf)==closed['final_elf']['sha256']
with (out/'check-nro.log').open('w') as log:
 subprocess.run([sys.executable,str(r/'scripts/check_nro.py'),str(nro),str(elf)],check=True,stdout=log,stderr=subprocess.STDOUT)
subprocess.run([sys.executable,str(r/'scripts/e2_audit_09_isa.py'),str(elf),str(out/'isa.json')],check=True)
current=json.loads((out/'isa.json').read_text());base=json.loads((r/'out/10-isa-audit.json').read_text())
def ops(d):return [(fn,re.sub(r'^[0-9a-f]+:\s*','',line)) for fn,line in d['observed_sme_sve']]
assert not current['prohibited'];assert ops(current)==ops(base),'ISA_EXCEPTION_SET_CHANGED'
# The linked member must be exactly the freshly instrumented object, including its compile closure.
member='src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o';obj=lib/'objects'/member
receipt=json.loads((lib/'receipts'/(member+'.json')).read_text());assert receipt['object_sha256']==sha(obj)
assert str(out/'overlay/include/t8_compute_checkpoint.h') in receipt['dependencies']
assert sha(obj)==hashlib.sha256(subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(lib/'libshadps4_videocore_sw2.a'),member])).hexdigest()
cat=json.loads((abi/'link-catalog.json').read_text());providers=[x for x in cat['providers'] if x.get('member')==member]
assert len(providers)==1 and providers[0]['sha256']==sha(obj) and providers[0]['path']==str(lib/'libshadps4_videocore_sw2.a')
symbol='_ZN6Vulkan13PipelineCache18GetComputePipelineEv'
asm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble='+symbol,str(elf)],text=True)
(out/'probe-final-disassembly.txt').write_text(asm)
for callee in ['lift_session_build','lift_session_run','lift_session_append_fatal']:
 assert len(re.findall(r'\bbl\b[^\n]*<'+callee+r'>',asm))==2,callee
raw=elf.read_bytes()
for text in [b'post_announce\0',b'get_return\0',b'T8_COMPUTE schema=1 build=%s run=%s call=1 pipeline=0x932923548f1 ']:assert text in raw,text
save('instrumented-link.json',{'status':'PASS','object':str(obj),'object_sha256':sha(obj),'receipt':str(lib/'receipts'/(member+'.json')),'source_sha256':receipt['source_sha256'],'mapped_provider':providers[0],'final_elf_sha256':sha(elf),'function':symbol,'synchronous_session_calls_per_callee':2,'probe_strings_in_exact_elf':True})
# Inherited ISA caveat preserved; establish the SME guard is still zero/read-only.
assert raw[:6]==b'\x7fELF\x02\x01'
phoff,shoff=struct.unpack_from('<QQ',raw,32);phentsize,phnum,shentsize,shnum=struct.unpack_from('<HHHH',raw,54)
sections=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+i*shentsize) for i in range(shnum)]
symtab=next(x for x in sections if x[1]==2);strings=sections[symtab[6]];names=raw[strings[4]:strings[4]+strings[5]]
needle=b'\0__aarch64_have_sme\0';assert names.count(needle)==1;name_offset=names.index(needle)+1
symbols=[x for x in struct.iter_unpack('<IBBHQQ',raw[symtab[4]:symtab[4]+symtab[5]]) if x[0]==name_offset];assert len(symbols)==1
address=symbols[0][4]
segments=[struct.unpack_from('<IIQQQQQQ',raw,phoff+i*phentsize) for i in range(phnum)]
seg=next(x for x in segments if x[0]==1 and x[3]<=address<x[3]+x[5]);value=raw[seg[2]+address-seg[3]];assert value==0 and not seg[1]&2
save('isa-comparison.json',{'status':'PASS','prohibited':0,'MRS_TPIDR_EL0':0,'inherited_observations':len(current['observed_sme_sve']),'opcode_function_sequence_matches_10':True,'sme_guard':hex(address),'sme_guard_value':value,'segment_flags':seg[1],'caveat':'Same 25 inherited SME/SVE observations as 10/09/08; five unwinder CNTD have no proven guard or reachability.'})
# Full formal QEMU gate is required, not merely the twelve probe tests.
gate=Path('/home/icasula/e2-t7-10b-qemu-20261124/formal-run/gate/0');result=json.loads((gate/'result.json').read_text());summary=json.loads((gate.parent/'summary.json').read_text())
log=(gate/'qemu.log').read_text();assert 'E2_IME' in log and 'IME_NAME opened backend=internal' in log
assert result['ime_seconds'] is not None and result['ime_seconds']>0
assert not result['contaminated_pids'] and all(v==0 for v in result['failures'].values())
assert summary==[result] and sha(gate/'qemu.log')==result['log_sha256']
probe=json.loads((out/'probe-contract/results.json').read_text());assert probe['status']=='PASS' and len(probe['cases'])==12
save('qemu-result.json',{'result':result,'summary':summary,'log':str(gate/'qemu.log'),'log_sha256':sha(gate/'qemu.log'),'scope':'CPU/runtime corpus 466 + VC mock; not Switch renderer, NVK or Horizon SVCs'})
# Both original 10 copies must remain byte-for-byte identical.
base10=json.loads((r/'docs/reports/integration-10-20261124/nro-build.json').read_text())['nro']
for path in [Path(base10['path']),Path('/mnt/v/masseffect/me1-sw2/dist/10-ME1-videocore-gc-profile-oom.nro')]:assert sha(path)==base10['sha256']
shared=Path('/mnt/v/masseffect/me1-sw2/dist')/nro.name;shutil.copy2(nro,shared);assert sha(shared)==sha(nro)
shutil.copy2(r/'dist'/(name+'.build.json'),shared.with_suffix('.build.json'))
commit=subprocess.check_output(['git','-C',str(r),'rev-parse','HEAD'],text=True).strip()
delivery={'status':'READY_FOR_SINGLE_REVIEW_BEFORE_FTP','task':'T7','branch':'e2/t7-nro10b','source_commit':commit,'base':'6c1d9689b8e52a131346f67eaa016da30564c3d1','probe':'0e50962763e4ab594f19054afc0df85e0a5d23ab','nro':manifest['nro'],'elf':manifest['elf'],'build_id':manifest['build_id'],'windows_path':'V:\\masseffect\\me1-sw2\\dist\\'+nro.name,'shared_copy_verified':True,'original10_preserved':base10,'gates':{'ABI':'PASS','check_nro':'PASS','ISA':'PASS','MRS_TPIDR_EL0':0,'QEMU':'PASS to IME','instrumented_link':'PASS','probe_contract':'12/12 PASS'},'evidence_root':str(out),'single_functional_change':'post-generation two durable compute boundary checkpoints; cache identity unchanged'}
# Write a normal Windows path into JSON (backslashes escaped by json.dumps only).
delivery['windows_path']=str(shared).replace('/mnt/v/','V:/').replace('/',chr(92))
save('delivery-manifest.json',delivery);shared.with_suffix('.delivery.json').write_text(json.dumps(delivery,indent=2)+'\n')
print(json.dumps(delivery,indent=2),flush=True)
