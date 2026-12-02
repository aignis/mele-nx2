"""Verify integrated delta equivalence and recover affected-member closure without tests."""
import pathlib,json,subprocess,hashlib
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2181-f2';G=['git','--git-dir='+str(R/'.git')];read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=read(W/'metadata/t2174/verification.json');recipe=read(O/'recipe.json');base=read(W/'metadata/tasks/T2175/receipt.json');delta=v['delta'];assert not subprocess.check_output(G+['diff',v['source_commit'],recipe['source_commit'],'--',*delta]);changed=subprocess.check_output(G+['diff','46d4b88e',recipe['source_commit'],'--name-only','--','renderer'],text=True).splitlines();assert sorted(changed)==sorted(delta)
for n in ['bank','registration-switch','registration-linux']:
 p=W/'metadata/t2174'/(n+'.json');assert read(p)==v['banks'][n] and v['banks'][n]['status'].startswith('PASS')
assert v['banks']['bank']['queries']==153660
hashes={u['sha256']:u['member'] for u in base['members']};observed={};bound=set()
for task in ['t2068-f2','t2098-f2','t2095-fetch-parser','t2142-f2','t2147-f2','t2152-f2','t2161-f2','t2170-f2','t2175-f2']:
 for p in (R/'out'/task).glob('*.receipt.json'):
  x=read(p);h=x.get('object',{}).get('sha256')
  if h not in hashes:continue
  name=hashes[h];bound.add(name);hits=[y['git_path'] for y in x['sources']+x['headers'] if y.get('git_path') in delta]
  if hits:observed.setdefault(name,set()).update(hits)
assert set(observed)=={x['member'] for x in v['objects']}=={u['unit'] for u in recipe['units']}
a=dict(task='T2181',base_archive=base['archive'],source_commit=recipe['source_commit'],source_equivalent_to_T2174=v['source_commit'],banked_delta_identical=True,delta=delta,affected_members={n:sorted(p) for n,p in observed.items()},closure=len(observed),registration_implementation_member='src__video_core__texture_cache__texture_cache.cpp.o',reused_banks=v['banks'],bank_inputs={str(p.relative_to(R)):sha(p) for p in [W/'metadata/t2174/verification.json',W/'metadata/t2174/bank.json',W/'metadata/t2174/registration-switch.json',W/'metadata/t2174/registration-linux.json']},limits=['No bank rerun; changed-file equivalence binds banked delta to integrated sources.','Closure uses actual selected generated receipts plus previously accredited T2175 closure; inherited members retain their existing provenance limits.'])
for gp in delta:
 assert 'BucketEntry' not in (O/'source'/gp).read_text() and 'Picked' not in (O/'source'/gp).read_text()
(O/'closure.json').write_text(json.dumps(a,indent=2)+'\n');print(json.dumps(dict(closure=a['closure'],affected=a['affected_members'],banked_delta_identical=True),indent=2))
