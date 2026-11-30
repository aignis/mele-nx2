from pathlib import Path
import hashlib,json
out=Path(__file__).resolve().parent
r=json.loads((out/'result.json').read_text()); u=json.loads((out/'unwinder-binding.json').read_text())
assert r['status']==u['status']=='PASS'
r['unwinder']=u
r['reproduce']='python3 '+str(out/'verify.py')+' && python3 '+str(out/'verify-unwinder.py')+' && python3 '+str(out/'finalize.py')
(out/'result.json').write_text(json.dumps(r,indent=2)+'\n')
files=sorted(p for p in out.iterdir() if p.is_file() and p.name!='SHA256SUMS')
(out/'SHA256SUMS').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.name+'\n' for p in files))
print(json.dumps({k:r[k] for k in ('status','binding','coverage','unguarded_unwinder_cntd','isa_exception_active','remaining_conditional_observations','input_manifest')},indent=2))
print('published_hashes',len(files))
