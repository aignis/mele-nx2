import json,subprocess,os,hashlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3211';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3211');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')]
p=json.loads((R/'out/t3208/plan.json').read_text());p['units']=[u for u in p['units'] if u['member']=='t3161_joint.o'];files={}
for row in p['units'][0]['mapping']:
 gp=row['git_path'];files[gp]=subprocess.check_output(G+['show',p['commit']+':'+gp])
gp='runtime/switch/source/t3161_joint.cpp';s=files[gp].decode();s='#include "lift_capture_context.h"\n'+s;s=s.replace('bool error=false;','bool error=!lift_capture_write_identity(f);');assert 'lift_frame_begin(id)' in s and 'lift_frame_end()' in s and 'lift_frame_cut(capture,cut)' in s;files[gp]=s.encode();gp='runtime/switch/source/lift_capture_context.h';files[gp]=subprocess.check_output(G+['show','c9c22855:'+gp]);p['units'][0]['mapping'].append(dict(git_path=gp))
env=dict(os.environ,GIT_INDEX_FILE=str(B/'index'));parent=subprocess.check_output(G+['rev-parse','integration/me1'],text=True).strip();subprocess.run(G+['read-tree',parent],env=env,check=True)
for gp,data in files.items():
 oid=subprocess.check_output(G+['hash-object','-w','--stdin'],input=data).decode().strip();subprocess.run(G+['update-index','--add','--cacheinfo','100644',oid,gp],env=env,check=True)
tree=subprocess.check_output(G+['write-tree'],env=env,text=True).strip();c=subprocess.check_output(G+['commit-tree',tree,'-p',parent],input='T3211 preserve T3208 hooks and E4 close; add E3 identity\n',text=True).strip();subprocess.run(G+['update-ref','refs/heads/e2/t3211-writer',c],check=True);p['commit']=c;(O/'plan.json').write_text(json.dumps(p,indent=2));print(c)
