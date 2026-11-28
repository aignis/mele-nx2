#!/usr/bin/env python3
"""Seal75b's exact objects and ABI/fast-path contract. Never link an NRO."""
from pathlib import Path
import hashlib,json,re,subprocess
r=Path(__file__).resolve().parents[2];o=r/'out/t805b';sw=o/'switch';b=sw/'candidate/build-runtime-lift-gfx'
base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1')
old=Path('/home/icasula/e3-t805-indirect75');receipt75=Path('/home/icasula/e2-t805-nro75/out/t805/delivery.json')
t='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(*cmd):return subprocess.check_output(list(map(str,cmd)),text=True)
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def git(*args):return run('git','-C',r,*args)
assert git('merge-base','HEAD','3e9e0ba6').strip()=='3e9e0ba68012b6058c02e7ce074ce2d8174004e4'
prior=json.loads(receipt75.read_text());assert prior['source_commit']=='d4b27539532180cec6ed460e5ec5428fc6775499'
assert prior['applied']=='65fc9087c8ef2619f1ff482ea7b9b3be1dd1063e'
#75 remains unmodified, including its diagnostic object pair and sampler.
for x in prior['selected']:assert sha(Path(x['object']))==x['sha256']
production=['runtime/bare/dispatch_guest.S','tools/gen_dispatch_table.py','scripts/patch_dispatch_counter.py']
for f in production:assert sha(r/f)==sha(old/f),f
for f in ['runtime/bare/guest_context_asm.h','runtime/bare/guest_context.h','runtime/switch/source/lift_session.c','runtime/switch/source/lift_threads.c','runtime/switch/source/lift_nro_io.c']:
 assert (r/f).read_bytes()==subprocess.check_output(['git','-C',str(r),'show','3e9e0ba6:'+f]),f
manifest=json.loads((sw/'objects.json').read_text());objects=manifest['objects'];assert len(objects)==2
for x in objects:assert sha(Path(x['object']))==x['sha256'] and x['depfile_exists']
cmd=json.loads((sw/'candidate-command.json').read_text());assert 'INDIRECT_STATS_FLAGS=' in cmd and 'INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE' in cmd
log=(sw/'candidate.log').read_text();assert 'LIFT_INDIRECT_STATS' not in log
asm=run(t+'objdump','-dr',b/'bare_dispatch_guest.o');lookup=run(t+'objdump','-dr',b/'dispatch_gen.o')
(b/'bare_dispatch_guest.disasm').write_text(asm);(b/'dispatch_gen.disasm').write_text(lookup)
nm=run(t+'nm','-S',b/'bare_dispatch_guest.o',b/'dispatch_gen.o')
for name in ['recomp_indirect_hits','recomp_indirect_slow','recomp_indirect_cache']:assert not re.search(r'\b'+name+r'\b',nm+asm+lookup)
assert not re.search(r'\b(?:ldxr|stxr|ldaxr|stlxr|ldadd\w*)\b',asm)
old_asm=run(t+'objdump','-dr',old/'out/t793/switch/candidate/build-runtime-lift-gfx/bare_dispatch_guest.o')
assert 'recomp_indirect_hits' in old_asm and re.search(r'\bldxr\b',old_asm) and re.search(r'\bstxr\b',old_asm)
assert '0000000000008000' in next(l for l in nm.splitlines() if l.endswith(' recomp_indirect_row_cache') and ' B ' in l)
assert 'stlr' in lookup and 'recomp_indirect_row_cache' in lookup
assert 'recomp_lookup_calls' in nm # Original70 lookup diagnostic retained.
fast={}
for name in ['_recomp_indirect_call','_recomp_indirect_jump']:
 body=asm.split('<'+name+'>:',1)[1];prefix=body[:re.search(r'\bbr\s+x16\b',body).end()]
 ins=re.findall(r'^\s*[0-9a-f]+:\s+[0-9a-f]{8}\s+([a-z0-9]+)\s*(.*)$',prefix,re.M)
 assert len(ins)==34,(name,len(ins))
 assert not any(op in ['bl','blr','sub','subs','adds','cmp','cmn','tst','msr','dmb','ldxr','stxr'] for op,args in ins if not (op=='sub' and args.startswith('w2,')))
 assert all(not re.search(r'\b(?:[qvd][0-9]+|nzcv|fpcr|fpsr)\b',args) for op,args in ins)
 assert ins[0]==('stp','x1, x2, [sp, #-32]!')
 assert ins[-3:]==[('ldp','x3, x17, [sp, #16]'),('ldp','x1, x2, [sp], #32'),('br','x16')]
 for token in ['lift_fast_diag_block','recomp_sample_enabled','lift_quota_left','ldar\tx17','tpidrro_el0','[x1, #504]']:assert token in prefix,token
 fast[name]={'instructions':len(ins),'scratch_bytes':32,'body_sha256':hashlib.sha256(prefix.encode()).hexdigest()}
assert asm.count('R_AARCH64_CALL26\tlift_diag_block')==2
assert asm.count('R_AARCH64_CALL26\trecomp_lookup_guest_row')==2
# Switch wrapper contains exactly the original dispatch, with the established diagnostic/TLS adaptation.
source=(r/'runtime/bare/dispatch_guest.S').read_text().lstrip('\ufeff').replace('\r','')
source=source.replace('    bl   me1_diag_block','    bl   lift_diag_block\n    ldr  x0, [sp, #16]')
assert (b/'bare_dispatch_guest.S').read_text()==source
assert str(r/'runtime/bare/guest_context_asm.h') in (b/'bare_dispatch_guest.d').read_text()
for p in objects:
 hdr=run(t+'readelf','-h',p['object']);assert 'AArch64' in hdr and 'ELF64' in hdr and 'little endian' in hdr
# Cache ABI is16-byte immutable rows,4096 atomic pointers, with alias enforcing pair compatibility.
patched=(b/'dispatch_gen_patched.c').read_text();assert '_Static_assert(sizeof(dispatch_row)==16' in patched
assert '__ATOMIC_RELEASE' in patched and 'alias("recomp_lookup_guest")' in patched
banks=json.loads((o/'stats-off/result.json').read_text());assert len(banks['cases'])==4
for f,h in banks['source_sha256'].items():assert sha(r/f)==h
slow=json.loads((o/'slow-row-stats-off/results.json').read_text());assert len(slow)==5 and all(x['status']=='PASS' for x in slow)
assert slow[0]['source_sha256']==sha(r/'runtime/bare/dispatch_guest.S')
# Resolve the actual70 diagnostic without mutating it. Relocatable proof only.
inherited={p.name:sha(p) for p in base.glob('*.o') if p.name not in ['bare_dispatch_guest.o','dispatch_gen.o']}
proof=o/'guest-contract.o';providers=[base/'lift_nro_io.o',base/'guest_context_asm.o']
link=[t+'ld','-r','--gc-sections','--undefined=_recomp_indirect_call','--undefined=_recomp_indirect_jump',*[x['object'] for x in objects],*map(str,providers),'-o',str(proof)]
subprocess.run(link,check=True,capture_output=True)
syms=run(t+'nm',proof)
for name in ['lift_diag_block','recomp_lookup_guest_row','_recomp_guest_context_v2']:
 assert any(l.split()[-1]==name and l.split()[-2] not in ['U','w','v'] for l in syms.splitlines())
diag=run(t+'objdump','-dr',base/'lift_nro_io.o');section=diag[diag.index('<lift_diag_block>:'):];section=section.split('Disassembly of section',1)[0]
assert 'lift_quota_tick' in section;(o/'diagnostic70.disasm').write_text(section)
assert inherited=={n:sha(base/n) for n in inherited}
save(o/'contract.json',{'fast':fast,'atomic_hit_counter_absent':True,'slow_counter_absent':True,'diagnostic70_preserved':True,'row_publication':'release/acquire; static immutable rows only','ABI':'ELF64 AArch64 LE; unchanged70 context headers; alias lookup pair; TLS via Switch+504; same source tree and depfiles','relocatable_link':link,'inherited70':inherited,'prior75_receipt_sha256':sha(receipt75)})
recipe={'build':['python3 tests/t805b/build_switch.py'],'tests':['python3 tests/t805b/stats_off.py --out out/t805b/stats-off','python3 tests/arm64/indirect/acceptance/run_slow.py --cache row --stats-off --out out/t805b/slow-row-stats-off','python3 tests/t805b/seal.py'],'integration':'Use a fresh exact70 build. Replace only these two objects plus their depfiles. Inherit ALL other70 runtime objects, corpus and video_core; do NOT use75 sampler/session/threads objects. Set INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE INDIRECT_STATS_FLAGS= (empty), DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1. Prevent recursive make rebuilding sealed inputs; clean-link/check_nro with final-object hash checks. Keep75 diagnostic separately.','review':'75b distinct candidate; full review and Switch physical validation pending; no NRO composition or FTP authorized here.'}
save(o/'recipe.json',recipe)
save(o/'delivery.json',{'variant':'75b','task':'T805/75b','base':manifest['base'],'branch':'e1/t805-indirect75b','source_commit':git('rev-parse','HEAD').strip(),'origin75':str(receipt75),'origin75_commit':prior['source_commit'],'applied':prior['applied'],'objects':objects,'recipe':str(o/'recipe.json'),'contract':str(o/'contract.json'),'stats_off_bank':str(o/'stats-off/result.json'),'slow_bank':str(o/'slow-row-stats-off/results.json'),'source_sha256':{f:sha(r/f) for f in production+['runtime/switch/Makefile.runtime-lift','runtime/bare/guest_context_asm.h','runtime/bare/guest_context.h','tests/t805b/build_switch.py','tests/t805b/stats_off.py','tests/t805b/seal.py','tests/arm64/indirect/acceptance/run_slow.py']},'inherited_objects':len(inherited),'diagnostics':'Original70 including lift_diag_block/quota and C lookup counter retained. No indirect hit/slow stats or75 CPU-window sampler upgrade.','excluded':['PF/74','HLE/76','NRO','FTP'],'physical_validation':False,'review':'PENDING full75b review and E2 clean final link/check_nro; no physical correctness/performance claim.'})
print('75B_SEAL_PASS objects=2 fast_instructions=34 each counters=absent diagnostic70=retained')
