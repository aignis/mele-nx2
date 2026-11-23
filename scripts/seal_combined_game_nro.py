"""Seal the review-only combined package after build and candidate controls (WSL)."""
import argparse,hashlib,json,shutil,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args();s=a.stage.resolve();root=Path(__file__).resolve().parents[1];h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((s/'build-manifest.json').read_text());build=m['build_id'];base=root.parent/'cpu-link-fp-integrated'
d=s/'delivery/me1';d.mkdir(exist_ok=False)
for f in (base/'candidate/me1').iterdir():
 if f.is_file():shutil.copyfile(f,d/f.name)
image=root.parent/'wt-yield/out/lift/guest_image.bin';shutil.copyfile(image,d/'guest_image.bin')
# 71566a6 and its complete sealed bank must remain immutable.
directed=root.parent/'runtime-thread-sd-review-v3';sealed=json.loads((directed/'review-manifest.json').read_text())['artifacts']
for rel,digest in sealed.items():assert h(directed/rel.replace('\\','/'))==digest,rel
(s/'directed-preservation.json').write_text(json.dumps({'status':'PASS','commit':'71566a6','files':len(sealed),'manifest_sha256':h(directed/'review-manifest.json')},indent=2))
for rel in ['scripts/check_combined_game_log.py','scripts/check_combined_game_candidate.py','scripts/seal_combined_game_nro.py','docs/combined-game-nro-review.md']:
 dst=s/'sources'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dst)
shutil.copyfile(root/'docs/combined-game-nro-review.md',s/'HORIZON.md')
shutil.copytree(root.parent/'combined-game-nro-abi-controls',s/'abi-controls')
# Full game data is an existing SD prerequisite; never silently replace it in this package.
(s/'delivery-manifest.json').write_text(json.dumps({'build_id':build,'files':{str(f.relative_to(s/'delivery')):h(f) for f in (s/'delivery').rglob('*') if f.is_file()},'prerequisites':['existing sdmc:/me1/ME1 game dump; title takeover with sufficient memory'],'no_transfer':True,'no_promotion':True},indent=2))
(s/'review-manifest.json').write_text(json.dumps({'build_id':build,'status':'REVIEW_ONLY','artifacts':{str(f.relative_to(s)):h(f) for f in s.rglob('*') if f.is_file() and f.name!='review-manifest.json'}},indent=2)+'\n');print('REVIEW_SEALED',build,h(s/'review-manifest.json'))
