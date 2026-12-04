from pathlib import Path
import subprocess,json,hashlib
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3049';G=['git','--git-dir='+str(R/'.git')];C=subprocess.check_output(G+['rev-parse','e2/t3049-cp-capture'],text=True).strip();rows=json.loads((O/'delta.json').read_text())['objects'];verified=[]
for row in rows:
 rec=json.loads(Path(row['receipt']).read_text())
 for x in rec['sources']+rec['headers']:
  assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
  raw=subprocess.check_output(G+['show',C+':'+x['git_path']]);assert hashlib.sha256(raw).hexdigest()==x['git_blob_sha256'],x['git_path']
  verified.append(dict(path=x['git_path'],compiled_commit=x['commit'],final_commit=C,sha256=x['git_blob_sha256']))
(O/'provenance.json').write_text(json.dumps(dict(status='PASS_CHANGED_OBJECTS_PARTIAL_DIAGNOSTIC',final_commit=C,entries=verified,objects=rows,inherited='Conserved by hash; no new source-to-object accreditation'),indent=2))
print('PASS',len(verified),'source/header blob entries match final tree')
