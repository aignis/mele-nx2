import os
"""Verify read-only console originals; create and enumerate a separate working copy."""
from pathlib import Path
import json,hashlib,shutil,struct,zlib,re,datetime
R=Path('V:/masseffect/me1-sw2');S=R/'out/thor-console-saves-20261202';O=R/'out'/os.environ.get('T1966_PACKAGE','t1966-thor-1g-continuation');O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((S/'manifest.sha256.json').read_text());assert m['complete'] and m['file_count']==15
files=[]
for x in m['files']:
 p=R/x['local'];assert p.is_relative_to(S) and p.is_file() and not p.is_symlink()
 assert x['complete'] and x['verified'] and p.stat().st_size==x['bytes'] and sha(p)==x['sha256']
 rel=p.relative_to(S);dest=O/'seed'/rel;dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():assert sha(dest)==x['sha256']
 else:shutil.copy2(p,dest)
 files.append(dict(relative=rel.as_posix(),sha256=sha(dest),bytes=dest.stat().st_size))
def psf(p):
 b=p.read_bytes();magic,version,k,d,count=struct.unpack_from('<4sIIII',b);assert magic==b'\0PSF';out={}
 for i in range(count):
  off,fmt,n,cap,v=struct.unpack_from('<HHIII',b,20+i*16);assert n<=cap and d+v+cap<=len(b)
  key=b[k+off:b.index(0,k+off)].decode();value=b[d+v:d+v+n]
  if fmt==0x0204:out[key]=value.rstrip(b'\0').decode()
  elif fmt==0x0404:out[key]=struct.unpack('<I',value)[0]
 return out
slots=[]
for name,kind in [('M1.John00@01','manual'),('M1.John00@AutoSave','autosave')]:
 p=O/'seed/268435457'/name;sfo=psf(p/'sce_sys/param.sfo');assert sfo['SAVEDATA_DIRECTORY']==name
 data=next(p.glob('*.ps4sav'));b=data.read_bytes();assert b[:4]==bytes.fromhex('c1832a9e');payload=zlib.decompress(b[24:])
 strings=[x.decode('ascii') for x in re.findall(rb'[ -~]{6,}',payload)]
 slots.append(dict(directory=name,kind=kind,psf=sfo,payload_sha256=hashlib.sha256(payload).hexdigest(),saved_map_strings=[x for x in strings if 'MapNOR' in x or 'Level BIOA_' in x],limits='Saved content only; not observed loaded guest state'))
result=dict(task='T1943',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_manifest_sha256=sha(S/'manifest.sha256.json'),original_root=str(S),working_root=str(O/'seed'),files=files,slots=slots,originals_verified=True,script_started=False)
(O/'save-inventory.json').write_text(json.dumps(result,indent=2)+'\n');print('VERIFIED',len(files),'files; manual and autosave enumerated; originals unchanged')
