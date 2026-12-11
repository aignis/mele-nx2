"""Read-only audit of nine historical Linux auxiliaries against canonical bank."""
import pathlib,json,hashlib,subprocess,datetime,functools
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2157-aux-audit';O.mkdir(exist_ok=True);M=W/'metadata/tasks/T2157';M.mkdir(parents=True,exist_ok=True);B=pathlib.Path('/tmp/me1-build/t2144');tree=B/'unified/src';S=B/'source';U=pathlib.Path('/home/icasula/e3-t5-f952-20261123');P=pathlib.Path('/home/icasula/e2-t1214-profiler')
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();identity=lambda p:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size) if p.is_file() else dict(path=str(p),missing=True)
old=read(R/'out/t2106-linux/result.json');commands={x['name']:x['command'] for x in old['commands']};replay=read(R/'out/t2115-linux/replay.json');bank=read(R/'out/t2144-linux-command/result.json');canonical_base=bank['base'];G=['git','--git-dir='+str(R/'.git')]
@functools.lru_cache(None)
def blob(gp):
 p=subprocess.run(G+['show',canonical_base+':'+gp],stdout=subprocess.PIPE,stderr=subprocess.PIPE);return hashlib.sha256(p.stdout).hexdigest() if p.returncode==0 else None
names=['liverpool','backend','readback','t8_diag_switches','lift_session','switch_capture','capture','profiler','replay'];rows=[]
for n in names:
 command=next(x['command'] for x in replay if x['name']=='replay-compile') if n=='replay' else commands[('diag' if n=='t8_diag_switches' else n)+'-compile'];src=pathlib.Path(command[command.index('-c')+1]);obj=pathlib.Path(command[command.index('-o')+1]);assert str(obj) in bank['link']['command'];gp=None;target=None
 if n=='liverpool':target=tree/'video_core/amdgpu/liverpool.cpp'
 elif n=='backend':target=S/'renderer/base133/layers/01/backend.cpp'
 elif n=='t8_diag_switches':target=tree/'t8_diag_switches.cpp'
 elif src.is_relative_to(W):gp=src.relative_to(W).as_posix()
 elif src.is_relative_to(P):gp=src.relative_to(P).as_posix()
 source=dict(historical_fixture=identity(src),canonical=identity(target) if target else dict(git_path=gp,bank_blob_sha256=blob(gp)))
 expected=sha(target) if target and target.is_file() else blob(gp) if gp else None;source['same_current_fixture_bytes_as_canonical']=(expected==sha(src)) if expected and src.is_file() else None
 source['same_after_crlf_normalization']=(expected==hashlib.sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()) if expected and src.is_file() else None
 if n=='switch_capture':source['recorded_T2106_source_hash']=old['profiler_source_sha256'];source['matches_recorded_source_hash']=sha(src)==old['profiler_source_sha256']
 deps=[];depfile=pathlib.Path(command[command.index('-MF')+1]) if '-MF' in command else None
 if depfile and depfile.exists():
  raw=depfile.read_text().replace('\\\n',' ');dep_target=raw.split(':',1)[0].strip();assert pathlib.Path(dep_target)==obj,(n,dep_target)
  for path in dict.fromkeys(raw.split(':',1)[1].split()):
   p=pathlib.Path(path);selected=None
   for marker in ['/renderer/base133/base/','/renderer/base133/layers/01/','/upstream/src/']:
    if marker in path:selected=tree/path.split(marker,1)[1];break
   if '/tmp/me1-build/t2106/include/' in path:selected=tree/path.split('/tmp/me1-build/t2106/include/',1)[1]
   if selected and selected.is_file():deps.append(dict(historical_current_fixture=identity(p),canonical=identity(selected),same_current_bytes=p.is_file() and sha(p)==sha(selected),same_after_crlf_normalization=p.is_file() and p.read_bytes().replace(b'\r\n',b'\n')==selected.read_bytes().replace(b'\r\n',b'\n'),historical_compile_hash_recorded=False))
 gaps=['No generated source-to-object receipt or historical source/header hash snapshot for this auxiliary.']
 if not depfile or not depfile.exists():gaps.append('No retained compiler dependency list; full header closure cannot be accredited.')
 changed=[x for x in deps if not x['same_current_bytes']];status='REBUILD_CHANGED_CANONICAL_FIXTURE' if source['same_after_crlf_normalization'] is False or any(not x['same_after_crlf_normalization'] for x in changed) else 'REBUILD_FOR_MISSING_PROVENANCE'
 if expected is None:gaps.append('Canonical source blob/path unavailable for '+str(gp))
 rows.append(dict(name=n,object=identity(obj),recorded_command=command,source=source,depfile=identity(depfile) if depfile else None,compared_project_dependencies=deps,current_fixture_header_mismatches=changed,classification=status,gaps=gaps,scope='Current retained fixture bytes only; not a claim about their bytes at historical compilation.'))
r=dict(task='T2157',bank_base=canonical_base,canonical_tree=str(tree),bank_status=bank['status'],auxiliaries=rows,counts={x:sum(y['classification']==x for y in rows) for x in set(y['classification'] for y in rows)},reconstruction_required=[x['name'] for x in rows],limits=['No historical auxiliary has complete source/header/object provenance in T2106/T2115; current source equality alone cannot authorize reuse.','Differences against canonical fixtures are distinct from demonstrated ABI failure.','T2106 session/profiler OFF and T2115 tests reused without rerun; this audit adds no functional PASS.','Read-only on E1 objects, source tree and scripts/t2127; no compiler/link/test/FTP/NRO invoked.'],inputs={str(p.relative_to(R)):sha(p) for p in [R/'out/t2106-linux/result.json',R/'out/t2115-linux/replay.json',W/'metadata/t2115/result.json',R/'out/t2144-linux-command/result.json']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
def verify_stable(x):
 if isinstance(x,dict):
  if 'path' in x and 'sha256' in x:assert sha(pathlib.Path(x['path']))==x['sha256'],'Input changed during audit: '+x['path']
  for y in x.values():verify_stable(y)
 elif isinstance(x,list):
  for y in x:verify_stable(y)
verify_stable(rows)
for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(dict(counts=r['counts'],members=[dict(name=x['name'],source_matches=x['source']['same_current_fixture_bytes_as_canonical'],header_mismatches=len(x['current_fixture_header_mismatches']),dependencies=len(x['compared_project_dependencies']),status=x['classification']) for x in rows]),indent=2))
