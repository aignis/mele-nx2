import json,subprocess,hashlib,pathlib
P=pathlib.Path
root=P('/mnt/v/masseffect/me1-sw2');out=root/'out/night-20261201/hle-indexed-133';tmp=P('/tmp/me1-build/t1768');tmp.mkdir(parents=True,exist_ok=True)
cmds=json.loads((root/'out/125-indirect-savedata-prepared/shim-compile-commands.json').read_text());cmd=next(c for c in cmds if '/home/icasula/e2-t1476-compose125/runtime/switch/source/sw_libc_shims125.c' in c)
src=cmd[cmd.index('-c')+1];cmd[cmd.index('-o')+1]=str(tmp/'baseline-shim.o')
p=subprocess.run(cmd,cwd='/mnt/c/Users/halco/AppData/Local/RelevoHost/data/worktrees/me1-sw2-f2c060',capture_output=True,text=True);(out/'reproduce-shim.log').write_text(p.stdout+p.stderr)
sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest()
r=dict(returncode=p.returncode,command=cmd,source_sha256=sha(src),expected=sha('/tmp/me1-build/t1763-N02/sw_libc_shims.o'))
if p.returncode==0:r.update(actual=sha(tmp/'baseline-shim.o'));r['exact']=r['actual']==r['expected']
(out/'reproduction.json').write_text(json.dumps(r,indent=2));print({k:v for k,v in r.items() if k!='command'})
