"""Seal the diagnostic package using the existing combined sealer, with its audit and guide."""
import argparse, hashlib, json, shutil, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);a=p.parse_args()
s=a.stage.resolve();pre=a.preflight.resolve();root=Path(__file__).resolve().parents[1];h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(script,*args):
 r=subprocess.run([sys.executable,str(root/'scripts'/script),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
 (s/(script+'.txt')).write_bytes(r.stdout);assert r.returncode==0,r.stdout.decode();print(r.stdout.decode().strip())
assert json.loads((s/'build-manifest.json').read_text())['stall_observer']
for rel in ['postlink.json','accessor.json','compile-provenance.json','timer-proof/results.json','controls/results.json']:
 assert (s/rel).is_file(),rel
if not (s/'review-manifest-base-seal.json').exists():
 run('seal_combined_game_nro.py','--stage',s)
 (s/'review-manifest.json').rename(s/'review-manifest-base-seal.json')
else:
 # Resume only after proving the complete base seal is unchanged.
 base=json.loads((s/'review-manifest-base-seal.json').read_text())
 for rel,d in base['artifacts'].items():assert h(s/rel)==d,rel
 (s/'resume-base-preservation.json').write_text(json.dumps({'base_seal_sha256':h(s/'review-manifest-base-seal.json'),'files_verified':len(base['artifacts'])}))
run('audit_stall_candidate.py','--stage',s)
# Preserve the already-executed observer tests and repeat the pair controls using the packaged source.
controls=s/'diagnostic-controls';controls.mkdir()
observer_checks=json.loads((pre/'observer-controls/results.json').read_text())
assert len(observer_checks)==5 and all(c['exit']==0 and c['output']=='PASS\n' for c in observer_checks)
shutil.copytree(pre/'observer-controls',controls/'observer-controls')
run('test_stall_pair.py','--out',controls/'pair-controls')
for rel in ['scripts/audit_stall_candidate.py','scripts/check_stall_pair.py','scripts/test_stall_pair.py','scripts/seal_stall_candidate.py','docs/combined-stall-diagnostic-nro.md','runtime/switch/test/test_stall_observer.py']:
 dst=s/'sources'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dst)
shutil.copyfile(root/'docs/combined-stall-diagnostic-nro.md',s/'HORIZON.md')
build=(s/'build-id.txt').read_text().strip()
(s/'diagnostic-delivery.json').write_text(json.dumps({'status':'REVIEW_ONLY_NOT_TRANSFERRED','build_id':build,'observer_source_commit':'89272a7','guide_sha256':h(s/'HORIZON.md'),'audit_sha256':h(s/'observer-audit.json'),'observer_enabled':True,'quota':1000,'spin_yield':0,'no_renderer_changes':True,'no_wait_changes':True,'scope':'local construction and controls, no Horizon execution'},indent=2))
manifest={'build_id':build,'status':'REVIEW_ONLY','artifacts':{str(f.relative_to(s)):h(f) for f in sorted(s.rglob('*')) if f.is_file() and f.name!='review-manifest.json'}}
(s/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for rel,d in manifest['artifacts'].items():assert h(s/rel)==d,rel
print('STALL_REVIEW_SEALED',build,len(manifest['artifacts']),h(s/'review-manifest.json'))
