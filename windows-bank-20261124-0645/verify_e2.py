from pathlib import Path
import json,hashlib,argparse
p=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--root',type=Path,default=Path(r'C:\Users\halco\e2-gcn-windows-20261124'));a=ap.parse_args();e=a.root
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
m=json.loads((e/'manifest.json').read_text());fixed=json.loads((e/'fixed-511-hashes.json').read_text());allfiles=json.loads((e/'input-hashes.json').read_text())
assert len(fixed)==511 and m['fixed_entries']==511 and m['fixed_mismatches']==0
assert h(e/'fixed-511-hashes.json')==m['reference_manifest_sha256']
for x in fixed:
 f=e/'source'/x['relative'];assert f.stat().st_size==x['bytes'] and h(f)==x['sha256'],x['relative']
assert len(allfiles)==574
for rel,digest in allfiles.items():assert h(e/'source'/rel)==digest,rel
lib=e/'build/gcn_recompiler.lib';assert lib.stat().st_size==7845038 and h(lib)=='447bbe9247a615a9066a40df4e3289194bbb23928a8ffb5494e1984742beae4d'
assert h(e/'build/compile_commands.json')==m['compile_commands_sha256']
(p/'e2-identity-verification.json').write_text(json.dumps(dict(fixed_entries_verified=511,all_files_verified=574,library_bytes=lib.stat().st_size,library_sha256=h(lib),manifest_sha256=h(e/'manifest.json'),readme_sha256=h(e/'README.txt'),compile_commands_sha256=h(e/'build/compile_commands.json')),indent=2));print('E2 identities PASS511/574')
