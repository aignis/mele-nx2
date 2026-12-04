"""Incremental Switch build from pinned accepted sources; selected unchanged archive retained."""
import hashlib,json,subprocess,sys,shutil,io,tarfile
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3264';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3264');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/e2/t3264-off-nro'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'runtime/switch/source','runtime/switch/profiler','runtime/bare']))) as t:t.extractall(S,filter='data')
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
selection=json.loads((R/'out/t3232/link-selection.json').read_text());templates={r['member']:json.loads(Path(r['receipt']).read_text()) for r in selection['objects'] if r['member'] in ['lift_session.o','lift_overlay.o','runtime_lift.o']};rows=[]
for name in ['lift_session.o','lift_overlay.o','runtime_lift.o','lift_autobench.o','lift_off_bench.o']:
 rec=templates[name if name in templates else 'lift_session.o'];source=rec['sources'][0];oldroot=source['local_path'][:-len(source['git_path'])].rstrip('/');cmd=[a.replace(oldroot,str(S)) for a in rec['command']];src=S/'runtime/switch/source'/name.replace('.o','.c');obj=B/name;dep=B/(name+'.d');cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in deps if Path(p).is_file() and Path(p).is_relative_to(S) and Path(p)!=src];gp=src.relative_to(S).as_posix();rp=O/(name+'.receipt.json')
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 target=O/name;shutil.copyfile(obj,target);rows.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=c));print('PASS',name,sha(target),flush=True)
# Backend and inline HUD already match selected accepted object; do not rebuild it.
backend=selection['archive']['backend'];rec=json.loads(Path(backend['receipt']).read_text());checks=[]
for name in ['renderer/base133/layers/01/backend.cpp','renderer/base133/layers/01/t8_fps_hud.h']:
 selected=next(x for x in rec['sources']+rec['headers'] if x.get('git_path')==name);data=subprocess.check_output(G+['show',c+':'+name]);assert hashlib.sha256(data).hexdigest()==selected['git_blob_sha256'];checks.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest(),selected_receipt=backend['receipt'],match=True))
(O/'handoff.json').write_text(json.dumps(dict(commit=c,objects=rows,backend_retained_exact_source=checks,archive=selection['archive']),indent=2)+'\n')

