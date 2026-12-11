"""Freeze raw committed Go blobs, directed bank; no corpus regeneration."""
from pathlib import Path
import subprocess,json,os,hashlib
G=Path('C:/src/PS4Recomp-t2350-e3');S=Path('C:/Users/halco/AppData/Local/RelevoHost/data/tmp/me1-t2350-5e3f6dd1');O=Path('V:/masseffect/me1-sw2/out/t2382-fp-corpus-plan')
C='158f436541bc1612b6ec14ced57d9d518d8aba42'
A=Path('V:/masseffect/me1-sw2/out/t2328-af-variant')
manifest=json.loads((A/'delivery-manifest.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
O.mkdir(parents=True,exist_ok=True)
checks=[]
for row in manifest['targets']['switch']['objects']:
 p=A/'sources'/(Path(row['member']).stem+'.s')
 assert sha(p)==row['source_sha256'],p
 checks.append(dict(path=str(p),sha256=sha(p)))
(O/'census-inputs.json').write_text(json.dumps(dict(sources=checks,reasons_sha256=sha(Path('V:/masseffect/me1-sw2/out/t2360-context-census/reasons.csv')),image_sha256=sha(Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin'))),indent=2))
O.mkdir(parents=True,exist_ok=True)
F=O/'frozen' ;F.mkdir(parents=True,exist_ok=True)
paths=subprocess.check_output(['git','-C',str(G),'ls-tree','-r','--name-only',C,'pkg/lifter','pkg/disasm','go.mod','go.sum'],text=True).splitlines()
rep={};hashes={}
for p in paths:
 if not (p.endswith('.go') or p in ('go.mod','go.sum')):continue
 b=subprocess.check_output(['git','-C',str(G),'show',C+':'+p]);f=F/p.replace('/','_');f.write_bytes(b);rep[str(S/p)]=str(f);hashes[p]=hashlib.sha256(b).hexdigest()
rep[str(S/'pkg/lifter/t2382_explain_test.go')]=str(Path(__file__).with_name('explain_test.go').resolve())
rep[str(S/'pkg/lifter/t2382_census_test.go')]=str(Path(__file__).with_name('census_test.go').resolve())
(O/'overlay.json').write_text(json.dumps({'Replace':rep}))
(O/'source-identity.json').write_text(json.dumps({'commit':C,'raw_git_blob_sha256':hashes},indent=2))
env=dict(os.environ,T2382_CASES=str(O/'cases.json'),T2382_ROOT='V:/masseffect/me1-sw2/out/t2328-af-variant',T2382_IMAGE='V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin',T2382_REASONS='V:/masseffect/me1-sw2/out/t2360-context-census/reasons.csv',T2382_CENSUS=str(O/'census.json'))
for cmd,name in [(['go','-C',str(S),'test','-overlay',str(O/'overlay.json'),'./pkg/lifter','-run','^TestT2382Census$','-count=1','-v'],'go.log'),(['go','-C',str(S),'vet','-overlay',str(O/'overlay.json'),'./pkg/disasm','./pkg/lifter'],'vet.log'),(['go','-C',str(S),'build','-overlay',str(O/'overlay.json'),'-gcflags=-m','./pkg/lifter'],'escape.log')]:
 with (O/name).open('w') as f:subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
print('PASS Go tests and vet',C)
