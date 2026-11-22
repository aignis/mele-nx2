"""Freeze one upstream source revision under an explicit experimental output directory."""
import argparse,hashlib,json,urllib.request,zipfile
from pathlib import Path
REVISION='f952ac205b8b31f52e47c37a15e0b22b9558f2aa'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
archive=out/'source.zip'
if not archive.exists():
 with urllib.request.urlopen('https://codeload.github.com/shadps4-emu/shadPS4/zip/'+REVISION,timeout=120) as src,archive.open('wb') as dst:
  while chunk:=src.read(1024*1024):dst.write(chunk)
root=out/'coherent'
with zipfile.ZipFile(archive) as z:
 prefix=z.namelist()[0]
 for entry in z.infolist():
  rel=entry.filename[len(prefix):]
  if entry.is_dir() or not(rel.startswith('src/') or rel in ['CMakeLists.txt','LICENSE','CMakePresets.json']):continue
  target=(root/rel).resolve()
  if root not in target.parents:raise RuntimeError('archive escapes output')
  target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(entry))
files=[dict(path=str(x.relative_to(root)),bytes=x.stat().st_size,sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in root.rglob('*') if x.is_file()]
(out/'source-manifest.json').write_text(json.dumps(dict(commit=REVISION,source_url='https://github.com/shadps4-emu/shadPS4/tree/'+REVISION,archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),files=files),indent=2))
print('frozen',len(files),'files')
