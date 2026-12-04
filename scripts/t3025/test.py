import importlib.machinery, importlib.util, pathlib, tempfile, json, hashlib
tool=pathlib.Path(__file__).resolve().parents[2]/'tools/sw2_ftp'
loader=importlib.machinery.SourceFileLoader('ftp_tree',str(tool));spec=importlib.util.spec_from_loader(loader.name,loader)
m=importlib.util.module_from_spec(spec);loader.exec_module(m)
class Fake:
    port=5000
    def __init__(self,mismatch=False):self.files={};self.dirs=[];self.cwd_path='/';self.mismatch=mismatch
    def sendcmd(self,c):raise m.ftplib.error_perm('502 unavailable')
    def mkd(self,p):assert p not in self.dirs;self.dirs.append(p)
    def cwd(self,p):self.cwd_path=p if p.startswith('/') else self.cwd_path.rstrip('/')+'/'+p
    def storbinary(self,c,f,blocksize):self.files[self.cwd_path+'/'+c[5:]]=f.read()
    def size(self,n):return len(self.files[self.cwd_path+'/'+n])+(1 if self.mismatch else 0)
    def close(self):pass
for mismatch in (False,True):
    with tempfile.TemporaryDirectory() as temp:
        d=pathlib.Path(temp);source=d/'source';source.mkdir();entries=[]
        for name,data in [('default.xex',b'XEX2'),('Layer0/Maps/a.xxx',b'123')]:
            p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            entries.append(dict(path=name,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
        manifest=d/'files.json';manifest.write_text(json.dumps(entries));fake=Fake(mismatch);connections=[]
        m.ftp_connect=lambda *a:connections.append(a) or fake
        m.list_entries=lambda *a:['me-nx-ru-t3022'] # existing root must be preserved
        args=m.build_parser().parse_args(['put-tree','--manifest',str(manifest),'--source',str(source),'--remote','/switch/me-nx-ru-t3022','--output',str(d/'output')])
        result=m.cmd_put_tree(args);r=json.loads((d/'output/receipt.json').read_text())
        assert len(connections)==1 and r['nro_directory'].startswith('/switch/me-nx-ru-t3022-')
        assert all((p==r['nro_directory'] or p.startswith(r['nro_directory']+'/')) for p in fake.dirs+list(fake.files))
        assert result==(3 if mismatch else 0)
        assert r['files_verified']==(0 if mismatch else 2)
        assert r['bytes_verified']==(0 if mismatch else 7)
        if not mismatch:assert len((d/'output/progress.jsonl').read_text().splitlines())==2
print('PASS one connection; existing namespace preserved; binary tree transfer; durable per-file SIZE; mismatch stops without credit')
