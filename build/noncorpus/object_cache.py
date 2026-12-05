"""Cache exact current-tree Git objects locally; preserve canonical repo identity."""
import argparse, hashlib, json, os, subprocess
from pathlib import Path
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument('--commit', required=True)
ap.add_argument('--cache', type=Path, required=True)
a = ap.parse_args()
root = Path('/mnt/v/masseffect/me1-sw2')
git = ['git', '--git-dir='+str(root/'.git')]
commit = subprocess.check_output(git+['rev-parse', a.commit], text=True).strip()
cache = a.cache.resolve()
assert cache.is_relative_to(Path('/home/icasula/me1-build'))
cache.mkdir(parents=True, exist_ok=True)
assert not (cache/'receipt.json').exists(), 'immutable cache already exists'
tree = subprocess.check_output(git+['ls-tree', '-r', '-t', '-z', commit])
objects = {commit, subprocess.check_output(git+['rev-parse', commit+'^{tree}'], text=True).strip()}
for entry in tree.split(b'\0'):
    if not entry: continue
    head, name = entry.split(b'\t', 1)
    mode, kind, oid = head.split()
    if kind in (b'blob', b'tree'): objects.add(oid.decode())
environment = dict(os.environ, GIT_OBJECT_DIRECTORY=str(cache))
pack = cache/'input.pack'
with pack.open('wb') as stream:
    subprocess.run(git+['pack-objects', '--stdout'], input=('\n'.join(sorted(objects))+'\n').encode(), stdout=stream, check=True)
with pack.open('rb') as stream:
    index = subprocess.check_output(git+['index-pack', '--stdin'], stdin=stream, env=environment, text=True).strip()
assert subprocess.check_output(git+['ls-tree', '-r', '-t', '-z', commit], env=environment) == tree
metadata = cache/'git-metadata'; metadata.mkdir()
(metadata/'HEAD').write_text(commit+'\n')
(metadata/'config').write_text('[core]\nrepositoryformatversion = 0\nbare = true\n')
(metadata/'refs').mkdir()
(metadata/'objects').symlink_to(cache, target_is_directory=True)
local_environment = dict(environment, GIT_DIR=str(metadata))
assert subprocess.check_output(['git', '-C', str(root), 'ls-tree', '-r', '-t', '-z', commit], env=local_environment) == tree
with pack.open('rb') as stream: digest = hashlib.file_digest(stream, 'sha256').hexdigest()
result = dict(commit=commit, canonical_repository=str(root), cached_objects=len(objects), pack_sha256=digest, pack_bytes=pack.stat().st_size, index=index, tree_identical=True, scope='Exact current commit/tree/blob objects only; not a clone, source fork or substitute repository. Git verifies native object IDs and pack checksum; normal receipt blob SHA256 checks remain active.')
result['git_metadata'] = str(metadata)
(cache/'receipt.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result), flush=True)
