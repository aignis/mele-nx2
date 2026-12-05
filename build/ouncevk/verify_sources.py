#!/usr/bin/env python3
from pathlib import Path
import subprocess,hashlib,sys,os,json
S=Path(sys.argv[1]);C=sys.argv[2];O=Path(sys.argv[3]);records=[]
entries=subprocess.check_output(['git','ls-tree','-rz','--full-tree',C],cwd=S).split(b'\0')
p=subprocess.Popen(['git','cat-file','--batch'],cwd=S,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
for entry in entries:
 if not entry:continue
 meta,name=entry.split(b'\t',1);mode,kind,oid=meta.split();name=name.decode()
 if kind!=b'blob':continue
 p.stdin.write(oid+b'\n');p.stdin.flush();head=p.stdout.readline();size=int(head.split()[-1]);blob=p.stdout.read(size);p.stdout.read(1)
 f=S/name;data=os.readlink(f).encode() if mode==b'120000' else f.read_bytes()
 assert data==blob,name
 records.append(dict(path=name,mode=mode.decode(),sha256=hashlib.sha256(data).hexdigest(),blob=oid.decode()))
p.stdin.close();p.wait();(O/'sources.json').write_text(json.dumps(dict(commit=C,files=records),indent=2)+'\n');print('SOURCE_BLOBS_PASS',len(records))
