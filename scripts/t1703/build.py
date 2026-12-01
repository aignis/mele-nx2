from pathlib import Path
import subprocess,sys,os,json,hashlib,io,shutil
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/cached-upload-on133');D=O/'t1703';os.environ['GIT_DIR']='/mnt/v/masseffect/me1-sw2/.git'
sys.path.insert(0,str(W/'scripts/t1690'));import compile_with_receipt as wrapper
commit=subprocess.check_output(['git','rev-parse','entrega/t1703-backend-headers'],text=True).strip();p=json.loads((D/'build-plan.json').read_text())
paths=sorted({p['source'][0]}|{x[0] for x in p['headers']});raw=subprocess.check_output(['git','cat-file','--batch'],input=''.join(commit+':'+x+'\n' for x in paths).encode());s=io.BytesIO(raw);cache={}
for path in paths:
 h=s.readline().decode().split();assert len(h)==3 and h[1]=='blob';b=s.read(int(h[2]));assert s.read(1)==b'\n';cache[path]=(h[0],hashlib.sha256(b).hexdigest())
wrapper._git_blob_info=lambda repo,c,gp:cache[gp]
cmd=p['command'];obj=cmd[cmd.index('-o')+1];dep=cmd[cmd.index('-MF')+1]
r,rc,out,err=wrapper.compile_with_receipt(object_path=obj,object_name='backend.cpp.o',receipt_path=str(D/'backend.cpp.o.receipt.json'),command=cmd,source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,sources=[tuple(p['source'])],headers=[tuple(x) for x in p['headers']],depfile=dep)
(D/'backend.cpp.o.log').write_text(out+err);assert rc==0,err[-3000:]
for row in r['sources']+r['headers']:assert row['sha256_before']==row['sha256_after']==row['git_blob_sha256']
shutil.copy2(obj,D/'backend.cpp.o');shutil.copy2(dep,D/'backend.cpp.o.d');print('PASS',r['object']['sha256'],r['duration_s'])
