import subprocess,json,re,hashlib,time,os
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1950-publication';cachefile=O/'blob-audit-cache.json';cache=json.loads(cachefile.read_text()) if cachefile.exists() else {}
def git(p,*a,input=None):return subprocess.check_output(['git','-c','safe.directory=*','-C',str(p),*a],input=input,stderr=subprocess.DEVNULL)
def batch(p,oids):
 c=subprocess.run(['git','-c','safe.directory=*','-C',str(p),'cat-file','--batch'],input=('\n'.join(oids)+'\n').encode(),capture_output=True,check=True);b=c.stdout;at=0;out={}
 for oid in oids:
  end=b.index(b'\n',at);head=b[at:end].split();n=int(head[2]);at=end+1;out[oid]=(head[1].decode(),b[at:at+n]);at+=n+1
 return out
def assess(oid,b):
 if oid in cache:return cache[oid]
 reasons=[]
 try:s=b.decode('utf-8-sig')
 except UnicodeDecodeError:s='';reasons.append('non-UTF8')
 if b'\0' in b:reasons.append('binary NUL')
 for pat,why in [(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY','private key'),(r'gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]+|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9]{30,}','credential pattern'),(r'https?://[^/\s:]+:[^/\s]+@','credential URL'),(r'(?:password|token|secret)\s*[:=]\s*[\"\x27]([^\"\x27\n]{8,})[\"\x27]','credential assignment'),(r'(?m)^\s*(?:L_)?(?:_?fn|block)_0x[0-9a-f]+[:(]','translated guest function'),(r'(?:0x[0-9a-fA-F]{2}\s*,\s*){48}','large embedded byte array'),(r'(?m)^[ \t]*[0-9a-f]{6,16}:\s+(?:[0-9a-f]{2,8}\s+){2,}','disassembly')]:
  if re.search(pat,s):reasons.append(why)
 x=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),signals=reasons);cache[oid]=x;return x
rows=[];data=json.loads((R/'out/t1947-publication/first-balance.json').read_text())
for repo in data['backups']:
 p=repo['repository'];refs=repo['refs']
 if not refs:continue
 commits=[l.split()[1] for l in refs];objects=git(p,'rev-list','--objects',*commits).decode().splitlines();oids=list(dict.fromkeys(l.split()[0] for l in objects));content=batch(p,oids)
 for refline in refs:
  ref,c=refline.split();paths=[]
  for l in git(p,'ls-tree','-r','--full-tree',c).decode().splitlines():
   info,path=l.split('\t',1);oid=info.split()[2];x=assess(oid,content[oid][1]);paths.append(dict(path=path,oid=oid,**x))
  rows.append(dict(repository=p,ref=ref,commit=c,parents=git(p,'rev-list','--parents','-n1',c).decode().strip().split()[1:],files=paths))
cachefile.write_text(json.dumps(cache,indent=2));(O/'backups-audit.json').write_text(json.dumps(rows,indent=2));print('branches',len(rows),'unique audited blobs',len(cache))
for r in rows:
 signals=[(f['path'],f['signals']) for f in r['files'] if f['signals']];print(r['ref'],len(r['files']),'signals',signals)
