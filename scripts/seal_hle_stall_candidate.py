"""Seal the dual observer review package; never transfers or promotes."""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();pre=a.preflight.resolve();root=Path(__file__).resolve().parents[1]
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();commands=[]
def run(script,*args):
 cmd=[sys.executable,str(root/'scripts'/script),*map(str,args)];r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(s/(script+'.txt')).write_bytes(r.stdout);commands.append({'command':cmd,'returncode':r.returncode});assert r.returncode==0,r.stdout.decode();print(r.stdout.decode().strip())
m=json.loads((s/'build-manifest.json').read_text());assert m['hle_observer'] and m['stall_observer']
for rel in ['postlink.json','accessor.json','compile-provenance.json','timer-proof/results.json','controls/results.json']:assert (s/rel).is_file(),rel
if not (s/'review-manifest-base-seal.json').exists():
 run('seal_combined_game_nro.py','--stage',s);(s/'review-manifest.json').rename(s/'review-manifest-base-seal.json')
else:
 base=json.loads((s/'review-manifest-base-seal.json').read_text())
 for rel,d in base['artifacts'].items():assert h(s/rel)==d,rel
run('audit_hle_stall_candidate.py','--stage',s);run('export_hle_imports.py','--stage',s)
controls=s/'diagnostic-controls';controls.mkdir()
checks=json.loads((pre/'observer-controls/results.json').read_text());assert len(checks)==5 and all(c['exit']==0 and c['output']=='PASS\n' for c in checks)
shutil.copytree(pre/'observer-controls',controls/'observer-controls')
run('test_stall_pair.py','--out',controls/'pair-controls');run('test_hle_stall_pair.py','--out',controls/'hle-pair-controls')
for rel in ['scripts/check_hle_stall_pair.py','scripts/test_hle_stall_pair.py','scripts/audit_hle_stall_candidate.py','scripts/export_hle_imports.py','scripts/seal_hle_stall_candidate.py','docs/combined-hle-stall-diagnostic-nro.md','docs/hle-active-fiber-observer.md','docs/combined-stall-diagnostic-nro.md']:
 dst=s/'sources'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dst)
# Keep build-time checker snapshots intact and also explicitly identify tools actually used after build.
(s/'preparation-commands.json').write_text(json.dumps({'build_commands':'build-manifest.json','postbuild':commands,'preflight':str(pre)},indent=2))
shutil.copyfile(root/'docs/combined-hle-stall-diagnostic-nro.md',s/'HORIZON.md')
(s/'diagnostic-delivery.json').write_text(json.dumps({'status':'REVIEW_ONLY_NOT_TRANSFERRED','build_id':m['build_id'],'nro':m['nro'],'observer_commits':['89272a7','9ad92c78c162ee5caf4f3224e9e19bca68d8e4a2'],'stall_observer':True,'hle_observer':True,'quota':1000,'spin_yield':0,'pause_context':False,'runtime_changes_since_9ad92c7':False,'executing_slot':'unobserved; active HLE can be suspended','review_required_before_transfer':True},indent=2))
manifest={'build_id':m['build_id'],'status':'REVIEW_ONLY_NOT_TRANSFERRED','artifacts':{str(f.relative_to(s)):h(f) for f in sorted(s.rglob('*')) if f.is_file() and f.name!='review-manifest.json'}}
(s/'review-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for rel,d in manifest['artifacts'].items():assert h(s/rel)==d,rel
print('HLE_STALL_REVIEW_SEALED',m['build_id'],len(manifest['artifacts']),h(s/'review-manifest.json'))
