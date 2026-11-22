"""Attach the exact verified input package to an already built experimental NRO."""
import argparse,hashlib,json,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--compiled',type=Path,required=True);p.add_argument('--verified',type=Path,required=True);a=p.parse_args()
b=a.build.resolve();compiled=a.compiled.resolve();verified=a.verified.resolve();proof=json.loads((verified/'results.json').read_text());rows={x['case']:x for x in proof['results']}
if not rows['gcn-entropy-positive']['passed']:raise RuntimeError('no successful entropy-source proof')
fixture=json.loads((verified/'entropy-fixture.json').read_text());source=verified/'entropy-resources.bin'
if hashlib.sha256(source.read_bytes()).hexdigest()!=fixture['resource_file_sha256']:raise RuntimeError('fixture hash changed')
if not(b/'ME1-GCN-F952.nro').exists() or 'RESULT: PASS' not in (b/'static.txt').read_text():raise RuntimeError('no checked NRO')
spv=compiled/'gcn-original.spv';spv_hash=next(x['sha256'] for x in proof['files'] if Path(x['path']).resolve()==spv)
if hashlib.sha256(spv.read_bytes()).hexdigest()!=spv_hash:raise RuntimeError('SPIRV differs from verified run')
shutil.copyfile(spv,b/'ME1-GCN-F952.spv');shutil.copyfile(source,b/'ME1-GCN-F952-resources.bin')
files=[b/'ME1-GCN-F952.nro',b/'ME1-GCN-F952-patched.elf',b/'ME1-GCN-F952.spv',b/'ME1-GCN-F952-resources.bin',verified/'results.json',verified/'entropy-fixture.json',Path(__file__)]
manifest=dict(build_id='E3-F952-GCN-v4',switch_executed=False,source_fixture=fixture,proof_case=rows['gcn-entropy-positive'],files=[dict(path=str(x),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files]);(b/'package-manifest.json').write_text(json.dumps(manifest,indent=2))
(b/'package-hashes.txt').write_text(''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in manifest['files'][:4]))
print(json.dumps(manifest['files'][:4],indent=2))
