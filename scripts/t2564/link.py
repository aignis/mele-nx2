"""Link only a fully recomposed T2561 closure; stop on concrete linker failure."""
from pathlib import Path
import hashlib,json,subprocess,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2564';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t2561');source=R/'out/t2561/build.json'
x=json.loads(source.read_text());assert x['status']=='CLOSURE_COMPILED_NOT_LINKED',x['status'];assert len(x['commands'])==194
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for row in x['commands']:
 assert row['rc']==0 and row['source_stable'];assert sha(Path(row['output']['path']))==row['output']['sha256']
recipe=json.loads((R/'out/t2158-native-aux/link-recipe.json').read_text());replacements={r['old_object']:r['output']['path'] for r in x['commands'] if 'old_object' in r}
for row in x['commands']:
 if row['name'].startswith('aux/'):replacements[str(R/'out/t2158-native-aux'/(row['name'][4:]+'.o'))]=row['output']['path']
cmd=[replacements.get(s,s) for s in recipe['command']];cmd[cmd.index('-o')+1]=str(B/'replay');cmd=[s.replace('out/t2158-native-aux/replay.map','out/t2564/replay.map') for s in cmd]
inputs=[]
for s in cmd:
 if s.endswith(('.o','.a')):
  p=Path(s);p=p if p.is_absolute() else Path('/home/icasula/e3-t5-f952-20261123/build')/p;assert p.is_file(),str(p);inputs.append(dict(path=str(p),sha256=sha(p)))
start=time.monotonic();p=subprocess.run(cmd,cwd='/home/icasula/e3-t5-f952-20261123/build',capture_output=True,text=True,timeout=240);(O/'link.log').write_text(p.stdout+p.stderr)
result=dict(task='T2564',source_commit=x['commit'],status='LINKED_NOT_EXECUTED' if p.returncode==0 else 'BLOCKED_LINK',command=cmd,rc=p.returncode,elapsed_seconds=time.monotonic()-start,inputs=inputs,limits=['Inherited external objects retained by hash; complete F4 source-to-object provenance not accredited.','No claim of real submit or readback before actual execution.'])
if not p.returncode:
 shutil_target=O/'native-replay';shutil_target.write_bytes((B/'replay').read_bytes());shutil_target.chmod(0o755);result['binary']=dict(path=str(shutil_target),sha256=sha(shutil_target))
(O/'link.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status']);print(p.stderr[-4000:])
