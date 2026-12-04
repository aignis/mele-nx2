"""Recover the bounded include census for the 105 project renderer units; no object compilation."""
from pathlib import Path
import subprocess,tarfile,io,json,concurrent.futures,hashlib,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3177';B=Path('/tmp/me1-build/t3177-deps');S=B/'source';S.mkdir(parents=True,exist_ok=True);g=['git','--git-dir='+str(R/'.git')]
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive','dee06e78','renderer/base133','runtime/switch/source','runtime/bare'])))as t:t.extractall(S,filter='data')
units=json.loads((R/'out/t1958-rebuild/replay-plan.json').read_text())['units'];project=[u for u in units if u['group']=='renderer'and u['command_kind']=='argv'and '-c'in u['command']and '/renderer/base133/'in u['command'][u['command'].index('-c')+1]]
def probe(u):
 c=[x.replace('/tmp/me1-build/t1958/final-src',str(S))for x in u['command']];name=u['unit'];c[c.index('-c')]='-M';c[c.index('-o')+1]=str(B/(name+'.txt'));c[c.index('-MF')+1]=str(B/(name+'.d'));c=[x for x in c if x not in ['-MD','-MMD']];
 if '--retry-failed'in sys.argv:c.insert(1,'-I/home/icasula/e3-t5-f952-20261123/upstream')
 p=subprocess.run(c,cwd=B,capture_output=True,text=True);path=B/(name+'.d');text=path.read_text()if path.exists()else '';headers=[x for x in text.replace('\\\n',' ').split()if x.endswith('t8_frame_profile.h')];(B/(name+'.log')).write_text(p.stderr);return dict(member=name,rc=p.returncode,headers=headers,depfile=str(path),depfile_sha256=hashlib.sha256(path.read_bytes()).hexdigest()if path.exists()else None,error=p.stderr[-400:]if p.returncode else '')
previous=[]
if '--retry-failed'in sys.argv:
 saved=json.loads((O/'dependency-census.json').read_text());bad={r['member']for r in saved['failed']};previous=[r for r in saved['results']if r['member']not in bad];project=[u for u in project if u['unit']in bad]
with concurrent.futures.ThreadPoolExecutor(max_workers=4)as pool:rows=previous+list(pool.map(probe,project))
# Later F2 replacements carry their own exact compiler dependency manifests.
for p in (R/'out/t2181-f2').glob('*.dependencies.json'):
 d=json.loads(p.read_text());headers=[h for h in d if h.endswith('/t8_frame_profile.h')];name=p.name.removesuffix('.dependencies.json');rows=[r for r in rows if r['member']!=name];rows.append(dict(member=name,rc=0,headers=headers,depfile=str(p),depfile_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),source='accepted T2181 generated dependency receipt'))
result=dict(project_units=len(rows),failed=[r for r in rows if r['rc']],consumers=[r for r in rows if r['headers']],results=rows);(O/'dependency-census.json').write_text(json.dumps(result,indent=2));print('census',len(rows),'failed',len(result['failed']),'consumers',','.join(r['member']for r in result['consumers']))
