"""Read-only validation of retained F0 artifacts and all41 recovered glslang objects."""
import argparse,hashlib,json,pathlib,subprocess,tempfile
ap=argparse.ArgumentParser();ap.add_argument('--root',type=pathlib.Path,required=True);a=ap.parse_args();root=a.root
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=read(root/'out/t1958-rebuild/replay-plan.json')
for u in old['units']:assert sha(root/u['artifact'])==u['candidate_sha256'],u['unit']
resolved=read(root/'out/t1975-f0/glslang-resolution.json');assert len(resolved)==41
with tempfile.TemporaryDirectory(prefix='t1975-verify-') as scratch:
 for u in resolved:
  candidate=root/u['artifact'];reference=pathlib.Path('/tmp/me1-build/t1958/renderer-reference')/u['unit']
  assert sha(candidate)==u['candidate_sha256'];assert sha(reference)==u['reference_sha256']
  hashes=[]
  for idx,p in enumerate([candidate,reference]):
   dest=pathlib.Path(scratch)/str(idx)
   subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy','--strip-debug',str(p),str(dest)],check=True)
   hashes.append(sha(dest))
  assert hashes[0]==hashes[1]==u['candidate_stripped_sha256'],u['unit']
r=read(root/'out/t1975-f0/receipt.json');assert not r['pending_glslang_units'];assert r['total_units']==253
print(json.dumps(dict(original_artifacts_verified=253,recovered_glslang_verified=41,counts=r['counts'],functional_differences_pending=0,nro_created=False)))
