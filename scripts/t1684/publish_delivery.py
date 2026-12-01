import pathlib,subprocess,os,json,datetime,sys
r='/home/icasula/e1-spin-fastpath/src';p=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/128d-crash-ab-prepared')
env=os.environ.copy();env['GIT_INDEX_FILE']='/tmp/t1684-delivery-index'
def g(*a,data=None):return subprocess.check_output(['git','-C',r,*a],env=env,input=data).decode().strip()
branch='entrega/1684-crash-ab';base=g('rev-parse','refs/heads/'+branch);g('read-tree',base)
files=['prepare.py','link_variant.py','qemu_check.py','publish_delivery.py','qemu-checks.json','preflight.json']
for v in sys.argv[1:]:
 assert (p/v/'verification.json').exists()
 files.extend(str(x.relative_to(p)) for x in (p/v).iterdir() if x.suffix in ['.json','.log'] and x.name not in ['preflight.json'])
for name in files:
 blob=g('hash-object','-w','--stdin',data=(p/name).read_bytes());dest=('scripts/t1684/'+name) if name.endswith('.py') else ('out/128d-crash-ab-prepared/'+name)
 g('update-index','--add','--cacheinfo','100644,'+blob+','+dest)
tree=g('write-tree');commit=g('commit-tree',tree,'-p',base,data=('T1684: clean isolated '+','.join(sys.argv[1:])+' composition, checks and directed QEMU evidence\n').encode())
remotes={}
for b in ['e2/t1684-crash-ab',branch]:
 g('update-ref','refs/heads/'+b,commit);g('push','origin',b);line=g('ls-remote','origin','refs/heads/'+b);assert line.split()[0]==commit;remotes[b]=line
receipt=dict(commit=commit,push_verified=True,remotes=remotes,variants=sys.argv[1:],utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
(p/'git-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
