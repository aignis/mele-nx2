from pathlib import Path
import re,json,hashlib
R=Path(__file__).resolve().parents[1];O=R/'out/t1214';C=O/'corpus';manifest=json.loads((O/'corpus-manifest.json').read_text());rows=[]
pattern=re.compile(rb'    // PF BEGIN\n    stp x29, x30, \[sp, #-16\]!\n    bl pf_bridge\n    \.word ([0-9]+), 0\n    \.quad ([0-9]+)\n    ldp x29, x30, \[sp\], #16\n    // PF END\n')
for row in manifest:
 source=C/(Path(row['name']).stem+'.s');data=source.read_bytes();matches=list(pattern.finditer(data));stripped=pattern.sub(b'',data)
 assert hashlib.sha256(stripped).hexdigest()==row['source_sha256'],row['name']
 assert data.count(b'// PF BEGIN')==len(matches),row['name']
 counts={}
 for m in matches:counts[m[1].decode()]=counts.get(m[1].decode(),0)+1
 rows.append(dict(name=row['name'],object_sha256=row['sha256'],instrumented_source_sha256=hashlib.sha256(data).hexdigest(),original_source_sha256=hashlib.sha256(stripped).hexdigest(),hooks=len(matches),events=counts))
(O/'corpus-source-proof.json').write_text(json.dumps(dict(status='PASS',objects=len(rows),hooks=sum(x['hooks'] for x in rows),normalization='Remove precisely the certified eight-line x29/x30 preserving pf_bridge hook blocks; all remaining bytes must match original utility source SHA256.',rows=rows),indent=2)+'\n');print('CORPUS SOURCE PASS',len(rows),sum(x['hooks'] for x in rows))
