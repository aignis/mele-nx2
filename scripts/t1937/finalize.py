"""Validate differential fault evidence; preserve exact corpus and LR+16 provider."""
from pathlib import Path
import hashlib,json,subprocess,re,gzip,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1937-thor-segv';B=R/'out/t1935-thor-sigill/corrected';T=Path('/tmp/me1-build/t1937')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
base=load(B/'manifest.json');variants={}
for v in ['diagnostic','casefold']:
 d=O/v;m=load(d/'manifest.json');p=load(d/'startup-proof.json');assert sha(m['binary']['path'])==m['binary']['sha256']==p['binary_sha256'];assert sha(d/'launch-manifest.json')==p['launch_manifest_sha256'];assert sha(d/'device/startup.log')==p['startup_log_sha256']
 assert m['corpus']==base['corpus'] and len(m['corpus'])==466 and m['tables133']==base['tables133'];assert m['provider_substitutions']==base['provider_substitutions']
 for x in m['corpus']+m['tables133']:assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
 for x in m['provider_substitutions']:assert sha(x['new_path'])==x['new_sha256'] and x['new_path'] in m['link_command']
 replaced={x['old']['name'] for x in m['t1937_replacements']}
 for x in m['unchanged_objects']:
  assert sha(x['retained_path'])==x['sha256']
  if x['name'] not in replaced:assert x['retained_path'] in m['link_command']
 for x in m['t1937_replacements']:assert sha(x['new'])==x['sha256'] and x['new'] in m['link_command'] and x['old']['retained_path'] not in m['link_command']
 log=(d/'device/startup.log').read_text();variants[v]={'binary':m['binary'],'manifest_sha256':sha(d/'manifest.json'),'startup':p,'replaced_objects':sorted(replaced),'faults':re.findall(r'HOST_BLOCK_FAULT[^\n]*',log),'submitflip_count':log.count('[vo] SubmitFlip')}
 with gzip.GzipFile(str(d/'startup.log.gz'),'wb',mtime=0) as f:f.write((d/'device/startup.log').read_bytes())
 cmd=['aarch64-linux-gnu-objdump','-d','--disassemble=pf_bridge',m['binary']['path']];s=subprocess.check_output(cmd,text=True);assert '#0x10' in s;(d/'pf_bridge.txt').write_text(s)
for path in O.rglob('*-receipt.json'):
 rec=load(path);body={k:v for k,v in rec.items() if k!='receipt_digest_sha256'};assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rec['receipt_digest_sha256'];assert rec['compile_returncode']==0
 for s in rec['sources']+rec['headers']:assert s['git_blob_sha256']==s['sha256_before']==s['sha256_after']
a=(O/'diagnostic/device/startup.log').read_text();b=(O/'casefold/device/startup.log').read_text();assert 'guest_rel=0x65786562696c8f' in a and 'T1937_REG x20=0x0' in a and 'method=0x161c7e0' in a and 'ret=0xffffffff80820005' in a
assert not variants['casefold']['faults'] and variants['casefold']['submitflip_count']>0 and 'ret=0x87a3c' in b and 'BioGame/CookedOrbis/Coalesced_INT.bin' in b
assert variants['diagnostic']['startup']['returncode']=='139';assert variants['casefold']['startup']['stop_reason']=='watchdog_timeout';assert variants['casefold']['startup']['environment']==variants['diagnostic']['startup']['environment']
assert load(O/'path-test.json')['rc']==0
for name in ['path_test','path_test.o']:shutil.copyfile(T/name,O/name)
assert sha(O/'path_test')==load(O/'path-test.json')['binary_sha256']
# Targeted static disassembly from exact ELF and guest bytes; no corpus recompilation.
cmd=['aarch64-linux-gnu-objdump','-d','--start-address=0x2a5a8a0','--stop-address=0x2a5a944',str(B/'lift-host-thor133-corrected')];(O/'original-fault-disassembly.txt').write_text(subprocess.check_output(cmd,text=True))
image=R/'out/lift/guest_image.bin'
for name,start,size in [('caller',0x6b6fb7,0x24),('reader',0x161cb70,0x282)]:
 with image.open('rb') as f:f.seek(start);chunk=f.read(size)
 tmp=T/(name+'.bin');tmp.write_bytes(chunk);cmd=['objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(start),str(tmp)];(O/(name+'-guest-disassembly.txt')).write_text(subprocess.check_output(cmd,text=True))
result={'task':'T1937','status':'CAUSE_DEMONSTRATED_EXECUTION_PASSED','baseline_commit':'c6c50c6e7f77351b24a236e9b3bb29e639e58edc','baseline_binary':base['binary'],'cause':'Linux host FIOS exact-case open rejects BIOGame while dump directory is BioGame; ENOENT makes guest reader method return NULL and caller dereferences it without check. Read-only host adapter resolves unique case-insensitive components after exact ENOENT. No file data fabricated or disk content changed.','attribution':{'observed_original_pc':'0x2a5a91c','symbol':'L_tso_done_84+0x18','object':'code_137.o','object_text_offset':'0x3470','guest_function':'_fn_0x6b6490','guest_instruction':'0x6b6fd6 call *0x60(%rax)','native_instruction':'0xf8706b80 ldr x0,[x28,x16]','null_origin':'guest RAX=0 returned by method 0x161c7e0 via global vtable 0x23dab98+8; guest 0x6b6fcd moves RAX to RBX; 0x6b6fd0 reads guest[0], ASCII /libexec; next load uses /libexec+0x60.','original_registers':{'x28':'0x7acb2f6000','x26':'0x2faf520','x19':'0x6365786562696c2f','x16':'0x6365786562696c8f','x20':'0x0','x24':'0x0'},'original_si_addr':'0x6578e02d98cc8f','address_explanation':'AArch64 top-byte ignore: (x28+x16)&0x00ffffffffffffff equals reported si_addr. Lower 56 bits match exactly.','prior_HLE':'sceFiosFHOpenSync, guest call 0x161cb84 return 0x161cb89, result 0xffffffff80820005; guest tests R14D at0x161cbd9, sets EBX=0 at0x161cbde, moves RBX into RAX at0x161cdd5.','diagnostic_pc':'0x2a5aa1c (same object offset after diagnostic main growth)','classification':{'provider':'host filesystem path spelling mismatch','ABI_corruption':'not observed; correct vtable and method preserved; corpus and bridge unchanged','guest_memory':'NULL reader, not arbitrary heap corruption; guest[0] matches exact image interpreter string','content':'file present and readable under actual spelling; not evidence of malformed Coalesced contents'}},'variants':variants,'preserved':['466 corpus133 objects','8 tables133','LR+16 native_off provider','all other providers including unavailable PSF'],'proof':'Same main diagnostic in A/B; only casefold B replaces lift_hle_platform.o. Successful Coalesced read 0x87a3c, subsequent package reads and SubmitFlip calls; 45s controlled watchdog termination, no fault.','limitations':['No visual renderer or menu claim','No save/load, Normandy or physical Switch equivalence','Inherited config-in-memory patches and placeholders remain','Historical inherited objects retained by hash only; PARTIAL_DIAGNOSTIC provenance'],'disk':subprocess.check_output(['df','-h','/','/mnt/c','/mnt/v'],text=True)}
assert (0x7acb2f6000+0x6365786562696c8f)&0x00ffffffffffffff==0x6578e02d98cc8f
(O/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],variants['casefold']['submitflip_count'],'SubmitFlip calls')
