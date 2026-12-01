import pathlib,subprocess,os,json,datetime
r='/home/icasula/e1-spin-fastpath/src';p=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/136-profile-owner-prepared');env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1708-delivery-index'
def g(*a,data=None):return subprocess.check_output(['git','-C',r,*a],input=data,env=env).decode().strip()
branch='entrega/1708-profile136';proc=subprocess.run(['git','-C',r,'rev-parse','--verify','refs/heads/'+branch],capture_output=True,text=True);base=proc.stdout.strip() if proc.returncode==0 else 'dcbcc1bc2db2b521dc1c2a4ceeef293b4e28e707';g('read-tree',base)
files=['compose.py','qemu_boundary.py','publish.py','qemu-boundary.json','credited-bank-results.json','credited-creation-error-check.json','compose-recipe.frozen.json','compile-receipt.json','historical-archive-proof.json','preflight.json','check_nro.json','check_nro.log','run-link.log','runtime-patch.log','link-checkpoint.json']
for n in ['verification.json','identity-comparison.json','provenance-manifest.json','provenance-gate.json']:
 if (p/n).exists():files.append(n)
for n in files:
 dest='scripts/t1708/'+n if n.endswith('.py') else 'out/136-profile-owner-prepared/'+n;blob=g('hash-object','-w','--stdin',data=(p/n).read_bytes());g('update-index','--add','--cacheinfo','100644,'+blob+','+dest)
tree=g('write-tree');commit=g('commit-tree',tree,'-p',base,data=b'T1708: isolated profile owner fix on exact 128c, clean link and provenance evidence\n');remotes={}
for b in ['e2/t1708-profile136',branch]:
 g('update-ref','refs/heads/'+b,commit);g('push','origin',b);line=g('ls-remote','origin','refs/heads/'+b);assert line.split()[0]==commit;remotes[b]=line
receipt=dict(commit=commit,push_verified=True,remotes=remotes,utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(p/'git-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
