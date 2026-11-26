#!/usr/bin/env python3
"""Extract verified Ubuntu arm64 packages locally; no dpkg install or global changes."""
import concurrent.futures, hashlib, json, lzma, re, subprocess, sys, urllib.request
from pathlib import Path
out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=True)
cache=out/'debs';cache.mkdir(exist_ok=True)
base='https://ports.ubuntu.com/ubuntu-ports/'
def fetch_index(pair):
 suite,component=pair;name=f'{suite}-{component}.xz';p=cache/name
 if not p.exists():p.write_bytes(urllib.request.urlopen(base+f'dists/{suite}/{component}/binary-arm64/Packages.xz',timeout=120).read())
 fields=[]
 for paragraph in lzma.decompress(p.read_bytes()).decode().split('\n\n'):
  row={}
  for line in paragraph.splitlines():
   if line and not line.startswith(' ') and ': ' in line:
    k,v=line.split(': ',1);row[k]=v
  if 'Package' in row:fields.append(row)
 return fields
locked=Path(__file__).with_name('packages.json')
if locked.exists():
 needed={r['Package']:r for r in json.loads(locked.read_text())}
else:
 pairs=[(s,c) for s in ['noble','noble-updates'] for c in ['main','universe']]
 packages={}
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for rows in pool.map(fetch_index,pairs):
   for r in rows:packages[r['Package']]=r
 needed={};pending=['libc++-19-dev','libc++abi-19-dev','libvulkan-dev','mesa-vulkan-drivers','libc6-dev','linux-libc-dev']
 while pending:
  name=pending.pop()
  if name in needed:continue
  if name not in packages:raise RuntimeError('missing package '+name)
  r=packages[name];needed[name]=r
  for dep in (r.get('Pre-Depends','')+','+r.get('Depends','')).split(','):
   names=[re.split(r'[ (:]',x.strip())[0] for x in dep.split('|') if x.strip()]
   valid=[x for x in names if x in packages]
   if valid:pending.append(valid[0])
   elif names:raise RuntimeError('missing dependency '+str(names))
def extract(r):
 p=cache/Path(r['Filename']).name
 if not p.exists():p.write_bytes(urllib.request.urlopen(base+r['Filename'],timeout=180).read())
 assert hashlib.sha256(p.read_bytes()).hexdigest()==r['SHA256'],p
 subprocess.run(['dpkg-deb','-x',str(p),str(out)],check=True)
 print(r['Package'],r['Version'],flush=True)
 return {k:r[k] for k in ['Package','Version','Architecture','Filename','SHA256']}
# Extract sequentially: packages can share directories and symlinks.
manifest=[extract(r) for r in needed.values()]
(out/'packages.json').write_text(json.dumps(manifest,indent=2)+'\n')

# Ubuntu packages assume the merged-/usr filesystem links.
for name in ["lib","bin","sbin"]:
 p=out/name
 if not p.exists():p.symlink_to("usr/"+name,target_is_directory=True)
