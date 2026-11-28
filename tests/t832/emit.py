"""Reproduce generated fixtures with a frozen external emitter, without editing it."""
from pathlib import Path
import shutil,subprocess,json,hashlib
r=Path(__file__).resolve().parents[2]
p=Path('/mnt/v/masseffect/me1-sw2/out/t832-emitter');src=Path('/mnt/v/masseffect/me1-sw2/out/pfof-pc-evaluation/lifter')
p.mkdir(parents=True,exist_ok=True)
for name in ('pkg','vendor'):
 if not (p/name).exists():shutil.copytree(src/name,p/name)
for name in ('go.mod','go.sum','LICENSE','AGENTS.md'):shutil.copy2(src/name,p/name)
(p/'cmd/t832').mkdir(parents=True,exist_ok=True)
shutil.copy2(r/'tests/t832/emitter.go.txt',p/'cmd/t832/main.go')
cmd=['/mnt/c/Program Files/Go/bin/go.exe','-C',r'V:\masseffect\me1-sw2\out\t832-emitter']
subprocess.run(cmd+['vet','-mod=vendor','./cmd/t832'],check=True)
x=subprocess.run(cmd+['run','-mod=vendor','./cmd/t832'],check=True,capture_output=True)
(p/'generated.json').write_bytes(x.stdout)
rows={str(f.relative_to(p)):hashlib.sha256(f.read_bytes()).hexdigest() for folder in ('pkg/lifter','pkg/disasm') for f in (p/folder).glob('*.go')}
for name,h in rows.items():assert hashlib.sha256((src/name).read_bytes()).hexdigest()==h
frozen=src.parent/'frozen-source.json';frozen_rows=json.loads(frozen.read_text())['files'];checked=0
for name,want in frozen_rows.items():
 name=name.replace(chr(92),'/')
 if name.startswith(('pkg/lifter/','pkg/disasm/')):
  assert hashlib.sha256((src/name).read_bytes()).hexdigest()==want,name;checked+=1
assert checked==52
(r/'out/t832/emitter-source.json').write_text(json.dumps({'snapshot':str(p),'original':str(src),'files':rows,'generated_from_exact_emitter':True,'game_block':False,'frozen_manifest_sha256':hashlib.sha256(frozen.read_bytes()).hexdigest(),'frozen_files_verified':checked,'generated_sha256':hashlib.sha256(x.stdout).hexdigest(),'main_sha256':hashlib.sha256((p/'cmd/t832/main.go').read_bytes()).hexdigest()},indent=2))
print('EMITTER PASS generated ADC16 and shifts from frozen source; vet PASS')
