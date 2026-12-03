"""Read-only 466-object plan and exact-reference coverage ledger."""
from pathlib import Path
import json,hashlib,collections,subprocess
O=Path('V:/masseffect/me1-sw2/out/t2382-fp-corpus-plan');A=Path('V:/masseffect/me1-sw2/out/t2328-af-variant');G='158f436541bc1612b6ec14ced57d9d518d8aba42'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
census=json.loads((O/'census.json').read_text());old=json.loads(Path('V:/masseffect/me1-sw2/out/t2371-fp-flags/census.json').read_text())
key=lambda r:(r['unit'],r['function'],r['pc'],r.get('pf_removed',r.get('pf_authorized')),r.get('af_removed',r.get('af_authorized')))
assert {key(r) for r in census['selected']}=={key(r) for r in old['selected']}
manifest=A/'delivery-manifest.json';rows=json.loads(manifest.read_text())['targets']['switch']['objects'];assert len(rows)==466
by=collections.defaultdict(list)
for r in census['sites']:by[r['unit']].append(r)
objects=[]
for r in rows:
 unit=Path(r['member']).stem;src=A/'sources'/(unit+'.s');obj=win(r['path']);assert sha(src)==r['source_sha256'];assert sha(obj)==r['sha256']
 sites=by[unit];auth=sum(s['pf_authorized'] or s['af_authorized'] for s in sites)
 objects.append(dict(member=r['member'],reference_source=str(src),source_sha256=sha(src),reference_object=str(obj),object_sha256=sha(obj),compare_sites=len(sites),authorized=auth,rejected=len(sites)-auth,application='pending_not_regenerated' if unit.startswith('code_') else 'retain_exact_synthetic_source_and_object',emit_input='out/t2213-f3-corpus/inputs/'+unit+'.s' if unit.startswith('code_') else None))
assert sum(r['compare_sites'] for r in objects)==18243
inputs=Path('V:/masseffect/me1-sw2/out/t2213-f3-corpus/inputs');source_inputs={p.name:sha(p) for p in sorted(inputs.glob('code_*.s'))};assert len(source_inputs)==465
refs={str(p.relative_to(Path('V:/masseffect/me1-sw2'))):sha(p) for p in [manifest,A/'generation.json',A/'generator-sources.json',Path('V:/masseffect/me1-sw2/out/t2330-af/F3-AF-ME1.nro'),Path('V:/masseffect/me1-sw2/out/t2330-af/F3-AF-ME1-nx2.elf'),Path('V:/masseffect/me1-sw2/out/t2360-context-census/reasons.csv'),Path('V:/masseffect/me1-sw2/out/wt-yield/out/lift/guest_image.bin')]}
reasons={flag:dict(collections.Counter(s[flag+'_reason'] for s in census['sites'] if not s[flag+'_authorized'])) for flag in ['pf','af']}
plan=dict(task='T2382',generator_commit=G,reference_generator='59d35b1ab73177231cc789ef0fd2f7902054fdcc',references_sha256=refs,objects=objects,replay_inputs_sha256=source_inputs,coverage=dict(objects=466,code_objects=465,synthetic_objects=1,compare_sites=18243,previously_static_certified_sites=199,newly_authorized_sites=0,rejected_sites=18044,pending_application_sites=199,affected_objects=sum(r['authorized']>0 for r in objects)),reason_mask_legend={'CALL':1,'RET':2,'mixed_local_external':4,'external_unknown':8,'architectural_reader':16,'unknown_instruction':32,'terminal':64},rejection_reasons=reasons,census_sha256=sha(O/'census.json'),limits=['199 are static certificates reproduced from T2371, not 199 dynamically executed guest PCs. Directed bank covers instruction classes.', 'Rejections remain disabled; no promised follow-up authorization.', 'No regeneration, compilation, F4 mutation, performance claim or console delivery. Synthetic module is retained by exact hash, not represented as a fresh generated code unit.'])
(O/'application-plan.json').write_text(json.dumps(plan,indent=2)+'\n')
R=Path(__file__).resolve().parents[2]/'metadata/t2382/verification.json';R.parent.mkdir(parents=True,exist_ok=True)
R.write_text(json.dumps(dict(task='T2382',status='PASS_READ_ONLY_PLAN_NO_REGENERATION',project_base='2ac65262a7fbc623f43ef5454ac2fc84d57d9ba5',generator_commit=G,coverage=plan['coverage'],rejection_reasons=reasons,evidence='out/t2382-fp-corpus-plan',application_plan_sha256=sha(O/'application-plan.json'),census_sha256=sha(O/'census.json'),references_sha256=refs,scripts_sha256={p.name:sha(p) for p in Path(__file__).parent.iterdir() if p.is_file()},recipe=['python scripts/t2382/census.py','python scripts/t2382/plan.py','python scripts/t2382/apply.py --plan <application-plan.json> --project-root <project-root> --out <new-empty-output> [--execute --generator-source <repo> --snapshot <existing-snapshot>]'],limits=plan['limits']),indent=2)+'\n')
print(json.dumps(plan['coverage']));print('PF/AF rejection categories',len(reasons['pf']),len(reasons['af']))
