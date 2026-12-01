import sys,json,subprocess,hashlib,shutil
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');o=root/'out/128c-crash-ab';commit=sys.argv[1]
sys.path.insert(0,str(w/'scripts'));import compile_with_receipt as wrapper
# Cache Git blob data using one cat-file batch; still hash the actual committed blob bytes.
jobs=json.loads((o/'build-jobs.json').read_text());paths=sorted(set([j['source_git'] for j in jobs]+[h[0] for j in jobs for h in j['headers']]))
batch=subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
cache={};contents={}
for p in paths:
 batch.stdin.write((commit+':'+p+'\n').encode());batch.stdin.flush();head=batch.stdout.readline().decode().split();assert head[1]=='blob',p
 data=batch.stdout.read(int(head[2]));assert batch.stdout.read(1)==b'\n';cache[p]=(head[0],hashlib.sha256(data).hexdigest());contents[p]=data
batch.stdin.close();batch.wait()
for j in jobs:
 for gp,lp in [(j['source_git'],j['source'])]+j['headers']:
  if lp.startswith('/tmp/me1-build/t1681-ab/'):
   Path(lp).parent.mkdir(parents=True,exist_ok=True);Path(lp).write_bytes(contents[gp])
  assert hashlib.sha256(Path(lp).read_bytes()).hexdigest()==cache[gp][1],lp
wrapper._git_blob_info=lambda repo,c,p:cache[p] if c==commit else (_ for _ in ()).throw(ValueError('commit mismatch'))
for j in jobs:
 v=j['variant'];n=j['name'];dst=o/v;dst.mkdir(exist_ok=True)
 receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=j['object'],object_name=n+'.o',receipt_path=str(dst/(n+'-compile-receipt.json')),command=j['command'],source_repo=str(root),source_commit=commit,sources=[(j['source_git'],j['source'])],headers=[tuple(h) for h in j['headers']],depfile=j['depfile'])
 (dst/(n+'-compile.log')).write_text(stdout+stderr)
 assert rc==0,(v,n,stderr[-2000:])
 for ent in receipt['sources']+receipt['headers']:assert ent['sha256_before']==ent['sha256_after']==ent['git_blob_sha256'],ent['local_path']
 shutil.copyfile(j['object'],dst/(n+'.o'));print(v,n,'compiled',receipt['object']['sha256'],flush=True)
