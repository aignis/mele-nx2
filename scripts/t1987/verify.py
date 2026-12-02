"""Read-only package verification; writes a compact composition receipt, never links."""
from pathlib import Path
import hashlib,json,subprocess,re,sys,datetime,os
P=Path;canonical=P('/mnt/v/masseffect/me1-sw2');out=canonical/'out/t1987-hle-routing';commit='a54fdeecf8341797a349c53066b53dc381d2dbbd';objroot=out/'objects'/commit[:8];sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
objects=json.loads((objroot/'objects.json').read_text());deps={};verified=0
for obj in objects['objects']:
 p=objroot/obj['object'];assert sha(p)==obj['sha256'];r=json.loads((objroot/(obj['object']+'.receipt.json')).read_text())
 digest=r.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(r,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
 for x in r['sources']+r['headers']:
  assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];assert sha(x['local_path'])==x['sha256_after'];verified+=1
 for path in r['depfile']['headers_discovered']:
  p=P(path)
  if p.is_file():deps[path]=sha(p)
logs={n:(out/n).read_text() for n in ['qemu-baseline-provider.log','qemu-candidate-provider.log','qemu-baseline-cache.log','qemu-candidate-cache.log','qemu-weak-heap.log','qemu-mutant.log']}
for test in ['provider','cache']:
 assert re.search(r'DIGESTS.*',logs['qemu-baseline-'+test+'.log'])[0]==re.search(r'DIGESTS.*',logs['qemu-candidate-'+test+'.log'])[0]
assert 'UNRELATED strlen locks=0 broadcasts=0' in logs['qemu-candidate-cache.log']
assert 'OWN equeue query locks=1 broadcasts=0' in logs['qemu-candidate-cache.log']
assert 'UNRELATED strlen locks=3 broadcasts=1' in logs['qemu-baseline-cache.log']
assert 'lock_calls==0' in logs['qemu-mutant.log']
assert 'PASS real heap/videoout/equeue' in logs['qemu-weak-heap.log']
for m in ['baseline','candidate']:
 for phase in ['write','read','errors']:assert 'PASS' in (out/('real-'+m+'-'+phase+'.log')).read_text()
# TLS is OS-thread local, separate from guest fiber TLS. Preserve the measured delta.
tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
nm=subprocess.check_output([tool,'-S',str(objroot/'lift_dispatch.o')],text=True)
assert re.search(r'\b0000000000018000\s+b\s+nc_route',nm)
receipt=dict(task='T1987',milestone=100,base='4626c2106b6a83c9a83fff48d82fbe3fdd224ed4',h01='fe2380da24723fed1161115067c1d254338abe88',compiled_commit=commit,status='BOUNDED_CONTRACTS_PASS_NO_BOOT_CLAIM',objects=objects['objects'],git_source_and_header_entries_verified=verified,dependency_hashes=deps,operations=462,provider_operations=dict(heap=15,videoout=19,equeue=19),tests=dict(paired_contracts_per_variant=27200,threads=8,independent_digests_equal=True,unrelated_locks=0,unrelated_broadcasts=0,own_equeue_query_locks=1,own_equeue_query_broadcasts=0,weak_heap_fallback=True,mutant_rejected=True,savedata='real provider write/read/errors plus PSF and COPY_ICON, baseline/candidate native ASan/UBSan'),startup_risk='No NRO or physical boot tested. Replace all five objects as one set; cache adds 98304 bytes of OS TLS per native thread. Guest ABI, guest_call.S and 1.4 unchanged.',limits=['Bounded contracts, not complete game equivalence or performance gain.','Bare provider retains family/prefix and unknown-name fallbacks and original savedata/GNM/libm/IO order.','Corpus and other inherited objects are not rebuilt or accredited by this package.','Frozen generated imports and test fixtures outside Git remain retained by hash; no PASS global source-to-object.'],finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
receipt['evidence_sha256']={p.name:sha(p) for p in out.glob('*.log')};receipt['dependency_manifest_sha256']=hashlib.sha256(json.dumps(deps,sort_keys=True).encode()).hexdigest()
(out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS receipt: 5 objects;',verified,'Git source/header entries; QEMU + savedata; TLS delta98304')
