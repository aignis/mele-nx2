from pathlib import Path
import shutil,json,hashlib,subprocess,tarfile
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1205';D=Path('/mnt/v/masseffect/me1-sw2/out/t1205');D.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name,source in [('source',T),('profiler',R/'runtime/switch/profiler')]:shutil.copytree(source,O/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
# The corpus remains available as individual Linux objects plus a portable bundle.
archive=O/'profiler-corpus.tar.gz'
with tarfile.open(archive,'w:gz',compresslevel=1) as tar:
 for directory in ['corpus','objects','runtime','source','profiler']:
  for p in sorted((O/directory).iterdir()):
   if p.is_file():tar.add(p,arcname=directory+'/'+p.name)
for p in sorted(D.glob('*.bin')):shutil.copyfile(p,O/p.name)
files={str(p.relative_to(O)):{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.rglob('*') if p.is_file() and p.name not in ['receipt.json','verification.log']}
receipt=dict(commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),branch='e1/t1205-profiler',files=files,corpus_unchanged_body=True,physical_switch=False,FTP=False)
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
for p in O.iterdir():
 if p.is_file():shutil.copyfile(p,D/p.name)
for name,source in [('source',T),('profiler',R/'runtime/switch/profiler'),('runtime-overlays',O/'runtime')]:shutil.copytree(source,D/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
print('PACKAGED',len(files),'files, corpus bundle',archive.stat().st_size,flush=True)
