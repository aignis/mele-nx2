import pathlib,subprocess,os,json,datetime
r='/home/icasula/e1-spin-fastpath/src';p=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/135-cached-upload-prepared');env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1702-delivery-index'
def g(*a,data=None):return subprocess.check_output(['git','-C',r,*a],input=data,env=env).decode().strip()
branch='entrega/1702-compose135';base=g('rev-parse','refs/heads/'+branch);g('read-tree',base)
files=['freeze.py','check_joint_abi.py','link.py','integration_host.py','publish.py','verification.json','preflight.json','frozen-inputs.json','joint-abi.json','archive-comparison.json','link-checkpoint.json','check_nro.json','check_nro.log','run-link.log','runtime-patch.log','integration-host.json','integration-host-build.log','integration-host.log']
for n in ['provenance-manifest.json','provenance-gate.json','identity-comparison.json']:
 if (p/n).exists():files.append(n)
files+=['frozen/'+n for n in ['compose-recipe.json','runtime-ui-recipe.json','overlay-recipe.json']]
for n in files:
 dest='scripts/t1702/'+n if n.endswith('.py') else 'out/135-cached-upload-prepared/'+n;blob=g('hash-object','-w','--stdin',data=(p/n).read_bytes());g('update-index','--add','--cacheinfo','100644,'+blob+','+dest)
tree=g('write-tree');commit=g('commit-tree',tree,'-p',base,data=('T1702: '+json.loads((p/'verification.json').read_text())['status']+'\n').encode());remotes={}
for b in ['e2/t1702-compose135',branch]:
 g('update-ref','refs/heads/'+b,commit);g('push','origin',b);line=g('ls-remote','origin','refs/heads/'+b);assert line.split()[0]==commit;remotes[b]=line
receipt=dict(commit=commit,push_verified=True,remotes=remotes,utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(p/'git-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
