"""Verify the corrected breadcrumb library against sealed89 and merged overlay."""
from pathlib import Path
import hashlib,json,subprocess,tempfile,shutil
R=Path(__file__).resolve().parents[1];O=R/'out/t1098';S=Path('/home/icasula/e3-t1076/out-v2');B=Path('/home/icasula/e2-t1062-nro89/out/t1059')
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
a=json.loads((S/'receipt.json').read_text());assert sha(S/'libshadps4_videocore_sw2.a')==a['library_sha256']=='8f64d7cc12058b97a5d45bfb2a0b42f8cff76496390e7b0c998b1665568123c7'
assert a['source_commit']=='236bec68eb1e1d2fe4d035448da210a0bdc95f7e'
with tempfile.TemporaryDirectory(dir=O) as tmp:
 subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','x',str(S/'libshadps4_videocore_sw2.a')],cwd=tmp,check=True)
 members={f.name:sha(f) for f in Path(tmp).iterdir()}
b=json.loads((B/'receipt.json').read_text())['members'];assert len(members)==186 and members==a['members'] and set(members)==set(b)
assert {k for k in members if members[k]!=b[k]}==set(a['rebuilt']) and len(a['rebuilt'])==3
from t1076_overlay import generate
with tempfile.TemporaryDirectory(dir=O) as tmp:
 tree=Path(tmp)/'tree';shutil.copytree(B/'tree',tree,symlinks=True);generate(tree,R)
 delta={str(f.relative_to(tree)):sha(f) for f in tree.rglob('*') if f.is_file() and (not (B/'tree'/f.relative_to(tree)).exists() or sha(f)!=sha(B/'tree'/f.relative_to(tree)))}
 assert delta==a['new_files']
assert not subprocess.check_output(['git','diff','b1aba42c','HEAD','--','runtime/switch'],cwd=R,text=True)
print('PASS 186 members, three substitutions, exact merged overlay; runtime sources unchanged')
