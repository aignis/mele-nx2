from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/renderer-lab';B=O/'baseline';W=Path('/tmp/me1-build/t1749-baseline');j=json.loads((O/'source-baseline.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert j['status']=='PASS_IDENTICAL' and len(j['results'])==15
P=B/'objects';P.mkdir(exist_ok=True)
for row in j['results']:
 name=row['member']
 for ext in ['', '.d','.log']:shutil.copy2(W/(name+ext),P/(name+ext))
 assert sha(P/name)==row['sha256']==row['expected_sha256']
 rc=R/row['receipt'];r=json.loads(rc.read_text());row.update(object=str((P/name).relative_to(R)),depfile=str((P/(name+'.d')).relative_to(R)),receipt_sha256=sha(rc),compiled_source_commits=sorted({s['commit'] for s in r['sources']}))
j['baseline_snapshot_commit']=j.pop('source_commit');j.update(artifact='out/night-20261201/renderer-lab/source-baseline.json',baseline_accredited=True,toggles_authorized=False,full_archive_reconstructed=False,dependency_comparison='resolved absolute paths; raw .d retained',distinct_dependencies=1666,git_frozen_project_files=1160,reference_recipe_sha256=sha(R/'out/night-20261201/renderer-diagnostics-recipe.json'),next_step='T351 changed ranges; diagnostics postponed pending live-resource guard differential',utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'source-baseline.json').write_text(json.dumps(j,indent=2));print('PASS promoted',len(j['results']),'objects;',j['compile_duration_total_s'],'seconds actual compiler time')
