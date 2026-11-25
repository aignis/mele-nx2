from pathlib import Path
import subprocess,json,sys,os,hashlib
r=Path(__file__).resolve().parents[2];o=Path(sys.argv[1]);o.mkdir(exist_ok=False);base=Path(sys.argv[2]);old=json.loads((base/'commands.json').read_text());rows=[]
def run(cmd,name,cwd=None,env=None):
 p=subprocess.run(list(map(str,cmd)),cwd=cwd,env=env,capture_output=True,text=True,timeout=120);(o/(name+'.log')).write_text(p.stdout+p.stderr);rows.append(dict(name=name,command=list(map(str,cmd)),cwd=str(cwd),rc=p.returncode));(o/'commands.json').write_text(json.dumps(rows,indent=2));print(name,p.returncode,flush=True);assert not p.returncode,(p.stdout+p.stderr)[-3000:]
cmd=next(x['command'] for x in old if x['name']=='bank-build');cmd[-1]=str(o/'bank.o');run(cmd,'bank-build')
link=next(x for x in old if x['name']=='link');cmd=[str(o/'bank.o') if x==str(base/'bank.o') else x for x in link['command']];cmd[cmd.index('-o')+1]=str(o/'bank');run(cmd,'link',link['cwd'])
prior=json.loads(Path('/home/icasula/e1-t65-evidence/vulkan-published/commands.json').read_text());baseenv=next(x['environment'] for x in prior if x['name']=='fixed-none');results=[]
modes=[sys.argv[4]] if len(sys.argv)>4 else ['direct','deferred']
for mode in modes:
 cases=[sys.argv[3]] if len(sys.argv)>3 else ['eos32','eop32','eop64','eop-clock','eop-perf','eop-noirq','eop-irq-only','release32','release64','release-clock','release-perf','release-undoc']+(['eos-gds','release-gds'] if mode=='deferred' else [])
 for case in cases:
  work=o/(mode+'-'+case);work.mkdir();(work/'data').mkdir();(work/'cache').mkdir();env={**os.environ,**baseenv,'XDG_DATA_HOME':str(work/'data'),'XDG_CACHE_HOME':str(work/'cache')}
  run(['/usr/bin/xvfb-run','-a',o/'bank',case,mode],mode+'-'+case,work,env);data=(work/'final.bin').read_bytes();assert data==(work/'expected.bin').read_bytes();results.append(dict(case=case,mode=mode,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),match=True));(o/'results.json').write_text(json.dumps(results,indent=2))
