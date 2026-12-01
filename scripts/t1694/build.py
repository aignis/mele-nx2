import sys,json,subprocess,hashlib,shutil
from pathlib import Path
root=Path('/mnt/v/masseffect/me1-sw2');w=Path('/mnt/v/masseffect/wt-e1-native-compose');o=root/'out/cached-upload-on133';commit=sys.argv[1]
sys.path.insert(0,str(w/'scripts'));import compile_with_receipt as wrapper
# Cache Git blob data using one cat-file batch; still hash the actual committed blob bytes.
jobs=json.loads((o/'runtime-ui-jobs.json').read_text());paths=sorted(set([j['source_git'] for j in jobs]+[h[0] for j in jobs for h in j['headers']]))
batch=subprocess.Popen(['git','-C',str(root),'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
cache={};contents={}
for p in paths:
 batch.stdin.write((commit+':'+p+'\n').encode());batch.stdin.flush();head=batch.stdout.readline().decode().split();assert head[1]=='blob',p
 data=batch.stdout.read(int(head[2]));assert batch.stdout.read(1)==b'\n';cache[p]=(head[0],hashlib.sha256(data).hexdigest());contents[p]=data
batch.stdin.close();batch.wait()
wrapper._git_blob_info=lambda repo,c,p:cache[p]
for j in jobs:
 receipt,rc,stdout,stderr=wrapper.compile_with_receipt(object_path=j['object'],object_name=j['name']+'.o',receipt_path=str(o/(j['name']+'-ui-receipt.json')),command=j['command'],source_repo=str(root),source_commit=commit,sources=[(j['source_git'],j['source'])],headers=[tuple(h) for h in j['headers']],depfile=j['depfile'])
 (o/(j['name']+'-ui-compile.log')).write_text(stdout+stderr);assert rc==0,stderr
 for e in receipt['sources']+receipt['headers']:assert e['sha256_before']==e['sha256_after']==e['git_blob_sha256'],e['local_path']
 shutil.copyfile(j['object'],o/(j['name']+'-ui.o'));print(j['name'],receipt['object']['sha256'],flush=True)
