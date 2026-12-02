import json,subprocess,hashlib,pathlib,sys
P=pathlib.Path;root=P('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/hle-indexed-133';tmp=P('/tmp/me1-build/t1768');here=P(__file__).parent
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
def run(n,c,cwd=None):
 p=subprocess.run(list(map(str,c)),capture_output=True,text=True,cwd=cwd,timeout=240);(out/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stderr[-1500:]);return p
cmds=json.loads((root/'out/125-indirect-savedata-prepared/shim-compile-commands.json').read_text());sc=next(c for c in cmds if '/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c' in c)
dc=json.loads((root/'out/125-runtime-diagnostic/evidence/commands.json').read_text())[1]
results=[]
for kind,cmd,cwd,obj in [('shim',sc,'/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-f2c060','sw_libc_shims.o'),('dispatch',dc,'/home/icasula/e1-t1472-runtime-diagnostic','lift_dispatch.o')]:
 src=P(cmd[cmd.index('-c')+1]);base=tmp/(kind+'-base.o');cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(base)
 if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(tmp/(kind+'.d'))
 run('reproduce-'+kind,cmd,cwd);assert sha(base)==sha('/tmp/me1-build/t1763-N02/'+obj),kind
 dst=out/(kind+'.c');run('patch-'+kind,[sys.executable,here/'patch.py',kind,src,dst]);cmd[cmd.index('-c')+1]=str(dst)
 for mode in ['OFF','ON']:
  c=cmd.copy();c[1:1]=['-DLIFT_HLE_INDEX133='+str(int(mode=='ON'))];c[c.index('-o')+1]=str(out/(mode+'-'+obj));run('compile-'+kind+'-'+mode,c,cwd)
 results.append(dict(kind=kind,source=str(src),source_sha256=sha(src),baseline_sha256=sha(base),reproduced_exact=True,command=cmd))
(out/'reproduction-pair.json').write_text(json.dumps(results,indent=2));print('PASS both effective objects byte-identical; OFF/ON compile')
