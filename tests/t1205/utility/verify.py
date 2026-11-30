from pathlib import Path
import json,hashlib,struct,tarfile,re
W=Path('/mnt/v/masseffect/me1-sw2/out/t1205/utility');r=json.loads((W/'receipt.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for name,e in r['files'].items():
 p=W/name;assert p.stat().st_size==e['size'] and sha(p)==e['sha256'],name
c=json.loads((W/'conclusions.json').read_text());assert c['commit']==r['commit'] and c['metrics']['meta']['lost']==0 and c['metrics']['windows']['post30s']['valid_main']>=100
for name in ['original2','off1','on1','on100','shim1','filtered100','helper100','callback100','callback1','depth512']:
 d=W/name;run=json.loads((d/'execution.json').read_text());assert sha(d/'t1205-guest')==run['binary_sha256'];b=(d/'device/samples.bin').read_bytes();h=struct.unpack_from('<4Q',b);assert len(b)==32+72*h[2]
 for s in struct.iter_unpack('<9Q',b[32:]):assert bool(s[4])==(s[6]==1)
with tarfile.open(W/'corrected-corpus.tar.gz') as t:
 entries={Path(e['name']).stem:e for e in json.loads((W/'corrected-manifest.json').read_text())}
 for name in t.getnames():
  if name.startswith('corrected/') and name.endswith(('.s','.o')):
   data=t.extractfile(name).read();e=entries[Path(name).stem]
   if name.endswith('.s'):data=re.sub(rb'    // PF BEGIN\n.*?    // PF END\n',b'',data,flags=re.S);expected=e['source_sha256']
   else:expected=e['sha256']
   assert hashlib.sha256(data).hexdigest()==expected,name
 names=t.getnames();assert sum(x.endswith('.s') for x in names)==466 and sum(x.endswith('.o') for x in names)==466
assert not c['nro'] and not c['ftp'];print('PASS portable hashes,466source/object pairs, exact run binaries, binary sample safety, phase metrics and bounded utility gate')
