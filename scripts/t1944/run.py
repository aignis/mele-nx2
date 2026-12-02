from pathlib import Path
import hashlib,json,shutil,subprocess,struct
R=Path('/mnt/v/masseffect/me1-sw2'); S=R/'out/thor-console-saves-20261202'; O=R/'out/t1944-console-inventory'; H=R/'scripts/t1944'
O.mkdir(exist_ok=True); manifest=S/'manifest.sha256.json'; m=json.loads(manifest.read_text()); rows=m['files']; assert len(rows)==15 and all(x['complete'] and x['verified'] for x in rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
listed=set(); inventory=[]
for row in rows:
 p=R/row['local'].replace('\\','/'); assert p.is_relative_to(S) and p.is_file(); assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'];listed.add(p)
 inventory.append(dict(path=str(p.relative_to(S)),bytes=p.stat().st_size,sha256=sha(p)))
assert listed==set(p for p in (S/'268435457').rglob('*') if p.is_file())
copy=O/'savedata'; assert not copy.exists(),'Refusing to overwrite previous copy';shutil.copytree(S/'268435457',copy/'268435457',copy_function=shutil.copy2)
app=O/'app0';app.mkdir(exist_ok=True)
slots=[]
for d in sorted((copy/'268435457').iterdir()):
 p=d/'sce_sys/param.sfo'; data=p.read_bytes(); magic,version,ks,vs,n=struct.unpack_from('<5I',data);assert magic==0x46535000
 fields={}
 for i in range(n):
  k,fmt,size,maximum,off=struct.unpack_from('<HHIII',data,20+16*i); key=data[ks+k:].split(b'\0')[0].decode();val=data[vs+off:vs+off+size]
  fields[key]=int.from_bytes(val,'little') if fmt==0x404 else val.rstrip(b'\0').decode('utf-8','replace') if fmt==0x204 else dict(bytes=len(val),sha256=hashlib.sha256(val).hexdigest())
 slots.append(dict(name=d.name,classification='autosave' if '@AutoSave' in d.name else 'manual' if d.name=='M1.John00@01' else 'profile',metadata=fields))
lib=R/'out/t1936-thor-savedata/host/libthor_savedata.a';before=sha(lib); B=Path('/tmp/me1-build/t1944');B.mkdir(parents=True,exist_ok=True)
commands=[['gcc','-O2','-I'+str(R/'scripts/t1936/source'),'-c',str(H/'enumerate.c'),'-o',str(B/'enumerate.o')],['g++','-pthread',str(B/'enumerate.o'),str(lib),'-o',str(B/'enumerate')],[str(B/'enumerate'),str(copy),str(app)]]
results=[]
for i,c in enumerate(commands):
 p=subprocess.run(c,capture_output=True,text=True,timeout=60);(O/f'command-{i}.log').write_text(p.stdout+p.stderr);results.append(dict(command=c,returncode=p.returncode));assert p.returncode==0,(i,p.stdout,p.stderr)
assert sha(lib)==before
for row in inventory:
 assert sha(S/row['path'])==row['sha256'] and sha(copy/row['path'])==row['sha256']
receipt=dict(task='T1944',manifest_sha256=sha(manifest),files=inventory,slots=slots,library_sha256=before,commands=results,enumeration=(O/'command-2.log').read_text(),limits=['Local host consumer of unchanged T1936 provider; no Thor launch or physical load certified','mtime preserved from downloaded originals; remote original mtime not certified','Remote verification was SIZE; SHA256 compares local download against E4 manifest'])
(O/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n');print(receipt['enumeration']);print('VERIFIED',len(inventory),'files',sum(x['bytes'] for x in inventory),'bytes')
