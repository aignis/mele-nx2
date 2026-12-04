"""Compile ready T3204 units using committed inputs and actual dependency receipts."""
import json,subprocess,hashlib,sys,shutil,re
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3204';B=Path('/tmp/me1-build/t3204');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for p in ('/mnt/c','/mnt/v','/tmp'):assert shutil.disk_usage(p).free>40*1024**3
source=json.loads((O/'source.json').read_text());c=source['commit'];assert (O/'remote.txt').read_text().split()[0]==c
keys=list(source['files']);data=subprocess.check_output(G+['cat-file','--batch'],input=('\n'.join(c+':'+p for p in keys)+'\n').encode());pos=0
for p in keys:
 end=data.index(b'\n',pos);n=int(data[pos:end].split()[2]);body=data[end+1:end+1+n];pos=end+n+2;t=S/p;t.parent.mkdir(parents=True,exist_ok=True);t.write_bytes(body)
plan=json.loads((O/'plan.json').read_text());rebase=lambda p:re.sub(r'/tmp/me1-build/[^/]+/source',str(S),p)
for u in plan['units']:
 for r in u['receipt']['sources']+u['receipt']['headers']:
  if r['origin']=='git':
   t=Path(rebase(r['local_path']));t.parent.mkdir(parents=True,exist_ok=True);t.write_bytes((S/r['git_path']).read_bytes())
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
results=[]
for u in plan['units']:
 if u['missing']:results.append(dict(member=u['member'],status='WAIT',missing=u['missing']));continue
 name=u['member'];cmd=[rebase(a) for a in u['recipe']];obj=B/'objects'/name;obj.parent.mkdir(exist_ok=True);dep=obj.with_suffix('.d');cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 cmd=[('-DR0V3_SOURCE_COMMIT="'+c+'"') if a.startswith('-DR0V3_SOURCE_COMMIT=') else a for a in cmd];dump=B/(name+'.class');cmd+=['-fdump-lang-class='+str(dump)]
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'dependencies.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-2000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();before={p:sha(p) for p in deps if Path(p).is_file()};src=cmd[cmd.index('-c')+1];gp=Path(src).relative_to(S).as_posix();headers=[(Path(p).relative_to(S).as_posix().replace('header-overlay/','renderer/base133/base/'),p) for p in before if Path(p).is_relative_to(S) and p!=src]
 recpath=O/(name+'.receipt.json');rec,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(recpath),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,src)],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-2000:];assert all(sha(p)==h for p,h in before.items());assert all(r['git_blob_sha256']==r['sha256_before']==r['sha256_after'] for r in rec['sources']+rec['headers'])
 text=dump.read_text();i=text.index('Class T8::Profile::Snapshots');layout=text[i:i+200];assert 'size=952' in layout
 target=O/name;shutil.copy2(obj,target);depout=O/(name+'.dependencies.json');depout.write_text(json.dumps(before,indent=2)+'\n');results.append(dict(member=name,status='PASS_COMPILED_SNAPSHOTS952',path=str(target),sha256=sha(target),receipt=str(recpath),receipt_sha256=sha(recpath),dependencies=str(depout),dependencies_sha256=sha(depout),snapshot_layout=layout,source_commit=c));(O/'objects.json').write_text(json.dumps(dict(task='T3204',source_commit=c,objects=results),indent=2)+'\n');print('PASS',name,sha(target),flush=True)
