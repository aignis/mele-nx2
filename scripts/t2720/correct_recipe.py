"""Correct inherited T2538 labels without recompiling or altering T2720 objects."""
from pathlib import Path
import sys,json,hashlib,subprocess
repo=Path(sys.argv[1]);out=repo/'out/t2720';recipe=json.loads((out/'recipe.json').read_text());C=recipe['source_commit'];base='1322890a';G=['git','-C',str(repo)]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
changed=subprocess.check_output(G+['diff','--name-only',base,C,'--','renderer/base133'],text=True).splitlines()
assert len(changed)==4 and not any('backend' in p or 't2538' in p for p in changed)
recipe['baseline']=subprocess.check_output(G+['rev-parse',base],text=True).strip()
recipe['changed']=changed;recipe['changed_identity']=[dict(git_path=p,sha256=hashlib.sha256(subprocess.check_output(G+['show',C+':'+p])).hexdigest())for p in changed]
objects=json.loads((out/'objects.json').read_text())['objects']
for u in recipe['units']:
 obj=out/u['unit'];receipt=out/(u['unit']+'.receipt.json');j=json.loads(receipt.read_text())
 u['object_sha256']=sha(obj);u['receipt_sha256']=sha(receipt)
 assert next(o for o in objects if o['member']==u['unit'])['sha256']==sha(obj)
 for key in ['sources','headers']:
  u[key]=[{k:e[k] for k in ['git_path','commit','git_blob_oid','git_blob_sha256','sha256_before','sha256_after']}for e in j[key]]
  assert all(e['commit']==C and e['git_blob_sha256']==e['sha256_before']==e['sha256_after'] for e in u[key])
recipe['correction']='T2731: corrected delta identity; existing compiled objects and original compile receipts unchanged'
target=Path(sys.argv[2]) if len(sys.argv)>2 else out/'recipe.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(recipe,indent=2)+'\n')
print('PASS corrected T2720:',len(changed),'delta paths;',len(recipe['units']),'exact objects;',sum(len(u['sources'])+len(u['headers'])for u in recipe['units']),'source/header identities')
