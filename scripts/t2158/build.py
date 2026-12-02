"""Rebuild auxiliary implementations unchanged against canonical bank headers; stop first error."""
import pathlib,json,hashlib,subprocess,shutil,datetime
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2158-native-aux';O.mkdir(exist_ok=True);B=pathlib.Path('/tmp/me1-build/t2158');(B/'sources').mkdir(parents=True,exist_ok=True);(B/'objects').mkdir(exist_ok=True);M=W/'metadata/tasks/T2158';M.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ident=lambda p:dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
a=read(W/'metadata/tasks/T2157/receipt.json');T=pathlib.Path(a['canonical_tree']);U=pathlib.Path('/home/icasula/e3-t5-f952-20261123');rows=[];recipes=[];result=dict(task='T2158',status='BUILDING',canonical_tree=str(T),bank_base=a['bank_base'],commands=rows,implementations='Existing T2106/T2115 auxiliary implementations copied byte-for-byte; no new source transforms or shims',limits=['No tests, NRO or link execution.','Stop at first dependency/compile failure.'])
def save():
 for p in [O/'receipt.json',M/'receipt.json']:p.write_text(json.dumps(result,indent=2)+'\n')
for row in a['auxiliaries']:
 n=row['name'];old=row['recorded_command'];src=pathlib.Path(row['source']['historical_fixture']['path']);local=B/'sources'/(n+src.suffix);shutil.copy2(src,local);assert sha(local)==row['source']['historical_fixture']['sha256'];obj=B/'objects'/(n+'.o');dep=O/(n+'.d');flags=old[:old.index('-c')];clean=[];i=0
 while i<len(flags):
  arg=flags[i]
  if arg in ['-MD','-MMD']:i+=1;continue
  if arg in ['-MF','-o'] :i+=2;continue
  # Redirect all project include roots to canonical definitions. External SDK roots unchanged.
  for root in ['/tmp/me1-build/t2099/source/renderer/base133/base','/tmp/me1-build/t2099/source/renderer/base133/layers/01',str(W/'renderer/base133/base'),str(W/'renderer/base133/layers/01'),str(U/'upstream/src'),'/tmp/me1-build/t2106/include']:
   arg=arg.replace(root,str(T))
  if arg=='-I'+str(U/'upstream'):arg='-I'+str(T.parent)
  clean.append(arg);i+=1
 if local.suffix=='.c':clean[0]='/usr/bin/clang-19';clean.append('-march=x86-64-v3')
 else:assert clean[0]=='/usr/bin/clang++-19' and '-stdlib=libc++' in clean
 clean[1:1]=['-I'+str(T)]
 cmd=clean+['-MD','-MF',str(dep),'-c',str(local),'-o',str(obj)];recipes.append(dict(name=n,command=cmd,source_original=ident(src),source_frozen=ident(local)))
 # Discover dependencies first, and hash every input before actual compilation.
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/(n+'.dependency-output'));p=subprocess.run(probe,cwd=U/'build',capture_output=True,text=True);(O/(n+'.dependency.log')).write_text(p.stdout+p.stderr)
 entry=dict(name=n,command=cmd,source_original=ident(src),source_frozen=ident(local),dependency_returncode=p.returncode);rows.append(entry)
 if p.returncode:result.update(status='BLOCKED_DEPENDENCIES',first_blocker=n,error=p.stderr[-12000:]);save();break
 paths=list(dict.fromkeys(str(pathlib.Path(s).resolve()) for s in dep.read_text().replace('\\\n',' ').split(':',1)[1].split()));before=[ident(pathlib.Path(s)) for s in paths if pathlib.Path(s).is_file()];entry['dependencies']=before
 p=subprocess.run(cmd,cwd=U/'build',capture_output=True,text=True);(O/(n+'.compile.log')).write_text(p.stdout+p.stderr);entry['compile_returncode']=p.returncode
 assert all(sha(pathlib.Path(x['path']))==x['sha256'] for x in before),'Dependency changed while compiling'
 if p.returncode:result.update(status='BLOCKED_COMPILE',first_blocker=n,error=p.stderr[-12000:]);save();break
 target=O/(n+'.o');shutil.copy2(obj,target);entry['output']=ident(target);entry['depfile']=ident(dep);save();print('PASS',n,flush=True)
else:result['status']='NINE_AUXILIARIES_COMPILED'
result['recipe']=recipes;result['compiler']={p:subprocess.check_output([p,'--version'],text=True).splitlines()[0] for p in ['/usr/bin/clang++-19','/usr/bin/clang-19']};result['utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
# Supply a link proposal, never execute it, only when all nine succeeded.
if result['status']=='NINE_AUXILIARIES_COMPILED':
 bank=read(R/'out/t2144-linux-command/result.json');mapping={x['object']['path']:rows[i]['output']['path'] for i,x in enumerate(a['auxiliaries'])};link=[mapping.get(s,s) for s in bank['link']['command']];(O/'link-recipe.json').write_text(json.dumps(dict(command=link,executed=False,bank_inputs_unchanged=True),indent=2))
print(json.dumps(dict(status=result['status'],first_blocker=result.get('first_blocker'),error=result.get('error')),indent=2))
