"""Verify compiler receipts and OFF-path relocations, publish E2 composition input."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime,re
root=Path(sys.argv[1]);commit=sys.argv[2];out=Path('/mnt/v/masseffect/me1-sw2/out/t1999-terminal-counters');objroot=out/'objects'/commit[:8]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
objects=json.loads((objroot/'objects.json').read_text());assert objects['commit']==commit
tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
verified=0
for o in objects['objects']:
 obj=objroot/o['object'];assert sha(obj)==o['sha256']
 r=json.loads((objroot/(o['object']+'.receipt.json')).read_text());digest=r.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for f in r['sources']+r['headers']:
  assert sha(f['local_path'])==f['sha256_before']==f['sha256_after']
  if f.get('origin')!='generated':assert f['git_blob_sha256']==f['sha256_after'];verified+=1
 for t in r['transformations']:
  for f in [t['script'],*t['inputs']]:
   assert sha(f['local_path'])==f['sha256_before']==f['sha256_after']
   if f.get('git_blob_sha256'):assert f['git_blob_sha256']==f['sha256_after']
  for f in t['outputs']:assert sha(f['local_path'])==f['sha256_after']
 for forbidden in ['lift_terminal_hle_enter','lift_terminal_hle_leave','lift_terminal_fast_enter','lift_terminal_fast_leave','lift_fast_count_local']:
  nm=subprocess.check_output([tool+'nm',str(obj)],text=True);assert forbidden not in nm,(obj,forbidden)
# Native TLS symbols, including the generated lookup counter, are not BSS globals.
for unit,names in [('lift_dispatch.o',['lift_hle_calls','lift_last_shim','lift_last_site','lift_fast_hle_calls']),('dispatch_gen.o',['recomp_lookup_calls'])]:
 symbols=subprocess.check_output([tool+'readelf','-sW',str(objroot/unit)],text=True)
 for name in names:assert re.search(r'\bTLS\s+GLOBAL\s+DEFAULT\s+\d+\s+'+name+r'$',symbols,re.M),name
# Record effective source lines, as well as immutable blobs and object hashes.
effective={}
for path,pattern in [('runtime/switch/source/lift_dispatch.c',r'LIFT_CALL_DIAGNOSTICS|lift_hle_budget_calls|_Thread_local.*lift_'),('runtime/switch/source/sw_trampoline.S',r'LIFT_CALL_DIAGNOSTICS|bl lift_terminal|bl lift_fast_count_local'),('tools/gen_dispatch_table.py',r'recomp_lookup_calls|recomp_sample_enabled'),('scripts/patch_dispatch_counter.py',r'new =|_Thread_local|recomp_sample_enabled')]:
 effective[path]=[{'line':i,'text':s} for i,s in enumerate((root/path).read_text().splitlines(),1) if re.search(pattern,s)]
assert len({re.search(r'DIGESTS.*',(out/('qemu-'+m+'.log')).read_text())[0] for m in ['base','normal','diag']})==1
for m in ['normal','diag']:
 assert 'PASS fast ASM' in (out/('qemu-fast-'+m+'.log')).read_text()
 assert 'FIRST_LIMIT_CALL_RETURNED' in (out/('limit-'+m+'.log')).read_text() and 'calls=2' in (out/('limit-'+m+'.log')).read_text()
assert 'PASS lookup' in (out/'lookup-qemu.log').read_text()
receipt={'task':'T1999','milestone':101,'base':'0f17de30d6bca785c63c52b2b29383b883f85d25','compiled_commit':commit,'status':'DIRECTED_PASS_PENDING_E2_INTEGRATION_AND_PHASE_BOOT','objects':objects['objects'],'verified_git_source_header_entries':verified,'effective_sources':effective,'switch_tls_abi':'Replace all five objects together. Native TLS, not guest-fiber state. Rebuild host consumers with the updated TLS declarations.','diagnostics':'LIFT_CALL_DIAGNOSTICS on both dispatcher and trampoline opts in to per-call terminal and per-native-thread counters. Default OFF. Sampler/main fields explicitly scoped to their own thread, not process totals. recomp_sample_enabled separately enables TLS lookup sampling.','hle_limit':'Startup-configured process-wide budget retained; shared budget atomic only when lift_hle_limit is nonzero. No normal-path budget write.','coverage_limits':['No NRO link, physical boot, equivalence-global or performance claim.','Sealed generated dispatch-table input retained by SHA256, original generation lineage not accredited; entry bytes preserved by transformation.','Terminal context retains existing reentry/fiber limitations in opt-in diagnosis; no new guest-fiber lifecycle claim.'],'evidence':{p.name:sha(p) for p in out.glob('*.log')},'finished_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
(out/'compose-recipe.json').write_text(json.dumps({'base':'0f17de30','compiled_commit':commit,'replace_as_set':objects['objects'],'integrator':'E2 exclusively; do not write integration/me1 from E1','candidate':'No F1a changes, no 1.5','flags':'Inherited F0 T1958 per-unit commands, no LIFT_CALL_DIAGNOSTICS','reproduce':['python3 scripts/t1999/build.py '+commit,'python3 scripts/t1999/test.py /tmp/me1-build/t1999/source-'+commit[:8],'python3 scripts/t1999/lookup.py /tmp/me1-build/t1999/source-'+commit[:8],'python3 scripts/t1999/verify.py /tmp/me1-build/t1999/source-'+commit[:8]+' '+commit]},indent=2)+'\n')
print('PASS five objects; TLS symbols; no normal terminal/count relocations;',verified,'Git source/header entries; E2 package')
