"""Verify Liverpool include precedence using dependencies only; no object emission."""
import hashlib,json,pathlib,subprocess,sys
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2096-liverpool-include';O.mkdir(parents=True,exist_ok=True)
git=lambda *a:subprocess.check_output(['git','--git-dir='+str(R/'.git'),*a])
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
commit=git('rev-parse',sys.argv[1] if len(sys.argv)>1 else 'integration/me1').decode().strip();gp='renderer/base133/layers/01/t8_dirty_scanner.h'
blob=git('show',commit+':'+gp);inc=O/'include';inc.mkdir(exist_ok=True);header=inc/'t8_dirty_scanner.h';header.write_bytes(blob)
recipe=json.loads((W/'metadata/t2094/preparation.json').read_text());row=next(x for x in recipe['affected'] if 'liverpool' in x['unit'])
cmd=row['command'].copy();flag='-I'+str(inc)
if flag not in cmd:cmd.insert(1,flag)
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]='/dev/null';dep=O/'liverpool.d';probe[probe.index('-MF')+1]=str(dep)
if '-MD' in probe:probe.remove('-MD')
p=subprocess.run(probe,capture_output=True,text=True,cwd='/tmp/me1-build/t2068');(O/'preprocess.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();selected=[x for x in deps if pathlib.Path(x).name=='t8_dirty_scanner.h'];assert selected==[str(header)],selected
assert sha(header)==hashlib.sha256(blob).hexdigest()
row.update(command=cmd,effective_header=str(header),needs_include_precedence_fix=False,dependency_verification='metadata/t2096/preprocess.json')
recipe['required_adaptations'][0]='Liverpool include precedence verified by T2096. Re-export accepted integration commit header into the dedicated include overlay after T2093 integration; update the overlay path in the captured command and reverify depfile before compilation.'
(W/'metadata/t2094/preparation.json').write_text(json.dumps(recipe,indent=2)+'\n')
evidence=dict(task='T2096',status='PASS_DEPENDENCIES_ONLY',source_commit=commit,git_path=gp,selected_header=str(header),header_sha256=sha(header),git_blob_sha256=hashlib.sha256(blob).hexdigest(),depfile=str(dep),depfile_sha256=sha(dep),command=probe,compile_command=cmd,rc=p.returncode,objects_emitted=False,library_recompiled=False,consumption='Refresh only the dedicated header overlay from accepted integration commit after T2093; no E3 files modified.')
out=W/'metadata/t2096/preprocess.json';out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(evidence,indent=2)+'\n');print(evidence['status'],selected,sha(header))
