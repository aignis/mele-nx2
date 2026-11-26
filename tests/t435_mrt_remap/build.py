from pathlib import Path
import json,shlex,subprocess,concurrent.futures,hashlib
b=Path(__file__).resolve().parents[2]/'bank/t435';build=Path('/home/icasula/e3-t5-f952-20261123/build');cs=json.loads((b.parent/'t420/upstream-commands.json').read_text());d=b/'upstream';d.mkdir(exist_ok=True)
def run(pair):
 i,c=pair;cmd=[x.replace('\\"','"') for x in shlex.split(c['command'])];obj=d/('%03d.o'%i);rel=Path(c['file']).relative_to('/home/icasula/e3-t5-f952-20261123/upstream/src');override=b/'src'/rel;cmd.insert(1,'-I'+str(b/'src'));cmd[cmd.index('-c')+1]=str(override if override.exists() else Path(c['file']));cmd[cmd.index('-o')+1]=str(obj)
 with (d/('%03d.log'%i)).open('w') as f:p=subprocess.run(cmd,cwd=c['directory'],stdout=f,stderr=f)
 return {'source':c['file'],'source_sha256':hashlib.sha256(Path(c['file']).read_bytes()).hexdigest(),'original_output':c['output'],'output':str(obj),'command':cmd,'returncode':p.returncode}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 results=[]
 for r in pool.map(run,enumerate(cs)):
  results.append(r)
  if len(results)%10==0 or r['returncode']:print(len(results),r['returncode'],r['source'],flush=True)
(b/'provenance.json').write_text(json.dumps(results,indent=2));assert all(r['returncode']==0 for r in results)
old=json.loads((b.parent/'t420/provenance.json').read_text());mp={r['output']:results[i]['output'] for i,r in enumerate(old)}
link=json.loads((b.parent/'depth-audit/commands.json').read_text())[1];link=[mp.get(x,x) for x in link];link[link.index('-o')+1]=str(b/'replay');(b/'link.json').write_text(json.dumps(link))
with (b/'link.log').open('w') as f:subprocess.run(link,cwd=build,stdout=f,stderr=f,check=True)
print('LINK PASS',flush=True)
