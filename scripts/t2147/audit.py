"""Rediscover compiler dependencies and compare them to the bound legacy inputs."""
import pathlib,json,subprocess,hashlib,concurrent.futures,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2147-f2';T=pathlib.Path('/tmp/me1-build/t2147');(T/'objects').mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
a=read(W/'metadata/tasks/T2141/receipt.json');base=read(W/'metadata/tasks/T2142/receipt.json');hashes={u['member']:u['sha256'] for u in base['members']};recipe=read(O/'recipe.json');names=a['closure']['unresolved_provenance_or_effective_headers'];oldunits={u['member']:u for u in read(R/'out/t1958-rebuild/final-unit-results.json')['units'] if u['group']=='renderer'};glunits={u['member']:u for u in read(R/'out/t1975-f0/final-unit-results.json')['units'] if u['group']=='renderer'};inputs={u['path']:u['sha256_before'] for u in read(R/'out/t1958-rebuild/final-inputs.json')['inputs']};stable={u['path']:u for u in read(R/'out/t1975-f0/input-stability.json')}
rows=[]
for n in names:
 if n.startswith('src__'):continue
 u=glunits[n];t=u['t1975'];assert hashes[n]==t['candidate_sha256'] and t['compile_rc']==0 and t['reference_stripped_sha256']==t['candidate_stripped_sha256'];obj=R/'out/t1975-f0/objects/renderer'/n;assert sha(obj)==t['candidate_sha256'];deps=[];gaps=[]
 for p in u['compiler_dependency_paths']:
  x=stable.get(p);expected=x['before'] if x else inputs.get(p);actual=sha(p) if pathlib.Path(p).is_file() else None
  deps.append(dict(path=p,expected=expected,actual=actual));
  if expected is None or actual!=expected:gaps.append(p)
  if x and x['before']!=x['after']:gaps.append('unstable:'+p)
 rows.append(dict(member=n,kind='T1975_glslang',archive_sha256=hashes[n],candidate_sha256=sha(obj),correspondence='complete strip-debug equality',dependencies=deps,gaps=gaps,changes=[],project_dependencies=[d for d in deps if '/renderer/base133/' in d['path']],status='GAP' if gaps else 'REUSABLE_EFFECTIVE_INPUTS'))
def probe(u):
 n=u['unit'];c=u['command'].copy();dep=T/'objects'/(n+'.audit.d');c[c.index('-MF')+1]=str(dep);c[c.index('-c')]='-M';c[c.index('-o')+1]=str(T/(n+'.dependency-output'));p=subprocess.run(c,stdout=subprocess.PIPE,stderr=subprocess.PIPE);(O/(n+'.dependency.log')).write_bytes(p.stderr);assert p.returncode==0,p.stderr.decode()[-1500:]
 deps=list(dict.fromkeys(str(pathlib.Path(d).resolve()) for d in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()));old=oldunits[n];assert hashes[n] in [old['reference_actual_sha256'],old['candidate_sha256']];mapped=[];changes=[];gaps=[];used=set()
 for op in old['compiler_dependency_paths']:
  expected=inputs.get(op);target=op.replace('/tmp/me1-build/t1958/final-src',str(O/'source'))
  if '/out/t72/library/tree/' in op:
   suffix=op.split('/out/t72/library/tree/',1)[1];choices=[d for d in deps if d.endswith('/'+suffix)];target=choices[0] if len(choices)==1 else None
  if target not in deps:
   # Header precedence may select another layered version: record actual compiler selection.
   rel=target.split('/renderer/base133/',1)[-1] if target else '';suffix=rel.split('/',2)[-1] if rel.startswith('layers/') else rel.removeprefix('base/')
   choices=[d for d in deps if suffix and d.endswith('/'+suffix)];target=choices[0] if len(choices)==1 else None
  if target is None or target not in deps or expected is None:gaps.append(op);continue
  used.add(target);actual=sha(target);x=dict(recorded_path=op,effective_path=target,expected=expected,actual=actual);mapped.append(x)
  if actual!=expected:changes.append(x)
 added=[dict(path=d,sha256=sha(d)) for d in deps if d not in used];changes.extend(dict(added_dependency=x) for x in added)
 return dict(member=n,kind='T1958_rediscovered',archive_sha256=hashes[n],dependencies=mapped,added_dependencies=added,changes=changes,gaps=gaps,command=c,scheduler=[d for d in mapped if d['effective_path'].endswith('/vk_scheduler.h')],status='RECOMPILE' if changes else 'GAP' if gaps else 'REUSABLE_EFFECTIVE_INPUTS')
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:rows.extend(pool.map(probe,recipe['units']))
result=dict(task='T2147',source_commit=recipe['source_commit'],members=rows,recompile=[r['member'] for r in rows if r['changes']],gaps={r['member']:r['gaps'] for r in rows if r['gaps']},counts={s:sum(r['status']==s for r in rows) for s in set(r['status'] for r in rows)},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(O/'dependency-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='members'},indent=2))
