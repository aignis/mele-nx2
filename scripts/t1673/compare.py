"""Close bank source selection against published recipe; never run the bank."""
from pathlib import Path
import subprocess as sp,json,hashlib,zipfile,datetime
ROOT=Path('V:/masseffect/me1-sw2');O=ROOT/'out/profile-lifecycle-functional-bank'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(c,p):return sp.check_output(['git','show',c+':'+p])
recipe_path=ROOT/'out/profile-lifecycle-fix/compose-recipe.json';recipe=json.loads(recipe_path.read_text());index_path=O/'index.json';idx=json.loads(index_path.read_text());archive=O/idx['archive'];assert sha(archive.read_bytes())==idx['sha256']
assert recipe['ready'] is True
with zipfile.ZipFile(archive) as z:
 selection=json.loads(z.read('selection.json'));selected={x['path']:x for x in selection['identity']};captured={x['path']:x for x in selection['source_identity']}
 code=recipe['code_commit'];publication=recipe['commit'];assert idx['commit']==selection['commit']==code==recipe['sources']['commit']
 rows=[]
 for path,expected in recipe['sources']['files'].items():
  old=selected[path]['sha256'];code_sha=sha(blob(code,path));pub_sha=sha(blob(publication,path));snapshot='src/'+path
  captured_sha=sha(z.read(snapshot)) if snapshot in z.namelist() else None
  match=old==expected==code_sha==pub_sha and (captured_sha is None or captured_sha==expected)
  rows.append(dict(path=path,bank_sha256=old,recipe_sha256=expected,code_blob_sha256=code_sha,publication_blob_sha256=pub_sha,captured_source_sha256=captured_sha,match=match,execution_scope='source identity only; full buffer_cache not executed' if path.endswith('buffer_cache.cpp') else 'see bank selection and extraction boundaries'))
 # Also check every committed auxiliary source in the existing capture against publication.
 changed=sp.check_output(['git','diff','--name-only',code,publication,'--',*captured.keys()],text=True).splitlines()
 assert not changed,changed
 affected=[r['path'] for r in rows if not r['match']]
 result=dict(task='T1673',milestone=13,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='MATCH_SELECTION_CLOSED' if not affected else 'MISMATCH_TARGETED_REVIEW_REQUIRED',selection_closed=not affected,code_commit=code,publication_commit=publication,recipe_sha256=sha(recipe_path.read_bytes()),bank_archive_sha256=idx['sha256'],recipe_files_compared=len(rows),auxiliary_committed_sources_unchanged=len(captured),rows=rows,affected_paths=affected,bank_repeated=False,switch_compiled=False,limits=idx['limits'])
 (O/'recipe-comparison.json').write_text(json.dumps(result,indent=2))
 (O/'recipe-comparison-limits.txt').write_text('T1673 (correspondencia del banco).\nCode commit: '+code+'\nPublication commit: '+publication+'\nSelection closed: '+str(not affected)+'\nThe original bank archive remains immutable; this sidecar supersedes its provisional selection and pending compose-comparison metadata.\nNo test or compilation repeated. Source correspondence does not prove equivalence of host objects and Switch objects, final NRO selection, ISA or physical execution.\nThe full buffer_cache.cpp consumer was compared by source hash; the functional bank executes the real T351::Create boundary only.\n'+ '\n'.join(idx['limits'])+'\n')
with zipfile.ZipFile(O/'recipe-comparison.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ('recipe-comparison.json','recipe-comparison-limits.txt'):z.write(O/name,name)
 z.write(recipe_path,'compose-recipe.json')
comparison=O/'recipe-comparison.zip'
idx['status']='PASS_HOST_INTEGRATED_SELECTION_CONFIRMED' if not affected else idx['status'];idx['recipe_comparison']=result['status'];idx['selection_closed']=not affected;idx['code_commit']=code;idx['publication_commit']=publication;idx['comparison']={'path':comparison.name,'sha256':sha(comparison.read_bytes()),'bytes':comparison.stat().st_size};index_path.write_text(json.dumps(idx,indent=2));print(json.dumps({k:result[k] for k in ('status','recipe_files_compared','auxiliary_committed_sources_unchanged','affected_paths')}))
