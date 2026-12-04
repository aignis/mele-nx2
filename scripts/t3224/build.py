import json,subprocess,tarfile,io,re,hashlib
from pathlib import Path
repo=Path('/mnt/v/masseffect/me1-sw2');out=repo/'out/t3224/switch';out.mkdir(parents=True,exist_ok=True);root=Path('/tmp/me1-build/t3224/source');root.mkdir(parents=True,exist_ok=True)
commit=subprocess.check_output(['git','-C',str(repo),'rev-parse','e4/t3224-frame-writer'],text=True).strip()
a=subprocess.check_output(['git','-C',str(repo),'archive',commit,'runtime/switch/source','renderer/base133/layers/02/t8_guest_memory.h'])
with tarfile.open(fileobj=io.BytesIO(a)) as t:t.extractall(root,filter='data')
rows=[]
for previous,name in [('out/t3192-build/t3187_frame.o.receipt.json','t3187_frame.o'),('out/t3213/r0v3_capture.o.receipt.json','r0v3_capture.o')]:
 old=json.loads((repo/previous).read_text())
 for h in old['headers']:
  if h.get('origin')=='git' and not (root/h['git_path']).exists():
   dest=root/h['git_path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(subprocess.check_output(['git','-C',str(repo),'show',commit+':'+h['git_path']]))
 cmd=[re.sub(r'/tmp/me1-build/[^/]+/source',str(root),v) for v in old['command']];src=old['sources'][0]['git_path'];source=root/src
 cmd[cmd.index('-o')+1]=str(out/name);dep=str(out/(name+'.d'));cmd+=['-MD','-MF',dep]
 wrapper=repo/'out/wt-e2-fixed/scripts/t1987/compile_with_receipt.py'
 args=['python3',str(wrapper),'--object',str(out/name),'--output-receipt',str(out/(name+'.receipt.json')),'--source-repo',str(repo),'--source-commit',commit,'--source',src+'='+str(source),'--depfile',dep,'--depfile-repo-root',str(root)]
 for h in old['headers']:
  if h.get('origin')=='git' and (root/h['git_path']).is_file():args+=['--header',h['git_path']+'='+str(root/h['git_path'])]
 (out/(name+'.command.json')).write_text(json.dumps(args+['--']+cmd))
 p=subprocess.run(args+['--']+cmd,cwd=repo,capture_output=True);(out/(name+'.log')).write_bytes(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-1500:])
 rec=json.loads((out/(name+'.receipt.json')).read_text());rows.append(dict(object=rec['object'],receipt=str(out/(name+'.receipt.json')),source=rec['sources']))
(out/'handoff.json').write_text(json.dumps(dict(task='T3224',source_commit=commit,objects=rows,inventory='8 streams: profile, CPU, segments, breakdown, tickets, present trace, joint-main, frame-cpu-waits',bank=str(repo/'out/t3224/latest.json')),indent=2));print('PASS',[(r['object']['name'],r['object']['sha256']) for r in rows])
