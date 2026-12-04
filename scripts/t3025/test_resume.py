import importlib.machinery,importlib.util,pathlib,tempfile,json,hashlib
loader=importlib.machinery.SourceFileLoader('tree',str(pathlib.Path(__file__).resolve().parents[2]/'tools/sw2_ftp'))
spec=importlib.util.spec_from_loader(loader.name,loader);m=importlib.util.module_from_spec(spec);loader.exec_module(m)
root='/switch/me-nx-ru-t3022/game_root'
class FTP:
    port=5000
    def __init__(self,foreign=False,bad=False):
        self.files={root+'/a':b'aaa',root+'/b':b'x'};self.here='/';self.events=[];self.bad=bad
        if foreign:self.files[root+'/c']=b'FOREIGN'
    def sendcmd(self,c):raise m.ftplib.error_perm('502 unavailable')
    def voidcmd(self,c):assert c=='TYPE I'
    def cwd(self,p):self.here=p if p.startswith('/') else self.here.rstrip('/')+'/'+p
    def storbinary(self,c,f,blocksize):self.files[self.here+'/'+c[5:]]=f.read()
    def size(self,n):
        self.events.append(('size',n));return len(self.files[self.here+'/'+n])+(1 if self.bad and '.partial-resume-' in n else 0)
    def rename(self,a,b):
        self.events.append(('rename',a,b));self.files[self.here+'/'+b]=self.files.pop(self.here+'/'+a)
    def close(self):pass
for foreign,bad in [(False,False),(True,False),(False,True)]:
    with tempfile.TemporaryDirectory() as temp:
        d=pathlib.Path(temp);src=d/'source';src.mkdir();prior=d/'prior';prior.mkdir();entries=[]
        for name,data in [('a',b'aaa'),('b',b'bb'),('c',b'cccc')]:
            (src/name).write_bytes(data);entries.append(dict(path=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        manifest=d/'files.json';manifest.write_text(json.dumps(entries))
        record=dict(entries[0],index=0,remote_size=3,local_sha256=entries[0]['sha256'])
        (prior/'progress.jsonl').write_text(json.dumps(record)+'\n')
        (prior/'receipt.json').write_text(json.dumps(dict(manifest=str(manifest),manifest_sha256=m.sha256_file(manifest),source=str(src),files_verified=1,bytes_verified=3,nro_directory='/switch/me-nx-ru-t3022',game_data_directory=root,current=dict(index=1,path='b',status='uploading'))))
        ftp=FTP(foreign,bad);connections=[];m.ftp_connect=lambda *a:connections.append(a) or ftp
        m.list_entries=lambda f,p:[k.rsplit('/',1)[1] for k in f.files if k.rsplit('/',1)[0]==p]
        args=m.build_parser().parse_args(['resume-tree','--previous',str(prior),'--output',str(d/'new')])
        code=m.cmd_resume_tree(args);r=json.loads((d/'new/receipt.json').read_text())
        assert len(connections)==1 and ftp.files[root+'/a']==b'aaa'
        assert code==(3 if foreign or bad else 0)
        if bad:
            assert ftp.files[root+'/b']==b'x' and r['files_verified']==1 and not any(x[0]=='rename' for x in ftp.events)
        else:
            assert ftp.files[root+'/b']==b'bb'
            assert any(k.startswith(root+'/b.preserved-') and v==b'x' for k,v in ftp.files.items())
        if foreign:assert ftp.files[root+'/c']==b'FOREIGN' and r['files_verified']==2
        if not foreign and not bad:assert r['files_verified']==3 and r['bytes_verified']==9
print('PASS resume: one connection; SIZE prefix; verified replacement before preserving partial; foreign file untouched; mismatch uncredited')
