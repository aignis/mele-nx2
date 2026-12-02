"""Collect generated receipts and reused T2093 bank without rerunning tests."""
import pathlib,json,hashlib,subprocess,shutil
R=pathlib.Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2098-f2';D=W/'metadata/t2098';D.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
obj=read(O/'objects.json');recipe=read(O/'recipe.json');bank=R/'out/t2093-f2-dirty-ranges/bank-final/bank.json';b=read(bank)
assert b['status']=='PASS_SCANNER_CONTRACTS_AND_CONTROLLED_CPU_WORKLOAD'
header=O/'source/renderer/base133/layers/01/t8_dirty_scanner.h';assert sha(header)==b['candidate_header_sha256']
deps=[]
for u in recipe['units']:
 cmd=u['command'];p=pathlib.Path(cmd[cmd.index('-MF')+1]);paths=p.read_text().replace('\\\n',' ').split(':',1)[1].split();selected=[x for x in paths if pathlib.Path(x).name=='t8_dirty_scanner.h'];assert selected==[str(header)],(u['unit'],selected)
 row=next(x for x in obj['objects'] if x['member']==u['unit']);rec=pathlib.Path(row['receipt']);assert sha(rec)==row['receipt_sha256'];assert sha(row['path'])==row['sha256'];shutil.copy2(rec,D/rec.name)
 deps.append(dict(unit=u['unit'],depfile=str(p),depfile_sha256=sha(p),selected_header=selected[0],header_sha256=sha(header),object_sha256=row['sha256']))
for name in ['recipe.json','objects.json','package.json']:shutil.copy2(O/name,D/name)
shutil.copy2(bank,D/'reused-t2093-bank.json')
head=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','refs/heads/e2/t2098-f2-ranges'],text=True).strip()
assert not subprocess.check_output(['git','--git-dir='+str(R/'.git'),'diff',recipe['source_commit'],head,'--','renderer/base133'])
verification=dict(integrated_recipe_commit=head,compiled_renderer_unchanged=True,task='T2098',status='PASS_SIX_ACCUMULATED_CONSUMERS_AND_187_MEMBERS',source_commit=recipe['source_commit'],dependencies=deps,bank=dict(path=str(bank),sha256=sha(bank),source_commit=b['source_commit'],reexecuted=False,header_matches=True),nro=False,ftp=False,thor=False,issue_5112_ready=False,phase_2_3='INCOMPLETE',thor_pending='T2097',limits=['No global provenance PASS; inherited source-to-object gaps remain.','No physical or GPU performance/equivalence claim.'])
(D/'verification.json').write_text(json.dumps(verification,indent=2)+'\n');print(verification['status'])
