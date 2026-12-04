"""Incremental Switch build from pinned accepted sources; selected unchanged archive retained."""
import hashlib,json,subprocess,sys,shutil,io,tarfile
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3304';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3304');S=B/'source';S.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
c=subprocess.check_output(G+['rev-parse','refs/heads/e1/t3304-phase-coordinator'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',c,'runtime/switch/source','runtime/switch/profiler','runtime/bare','renderer/base133/layers/01']))) as t:t.extractall(S,filter='data')
wrapper=B/'compile_with_receipt.py';wrapper.write_bytes(subprocess.check_output(G+['show','d51d6c1:scripts/t1987/compile_with_receipt.py']));sys.path.insert(0,str(B));from compile_with_receipt import compile_with_receipt
selection=json.loads((R/'out/t3232/link-selection.json').read_text());templates={r['member']:json.loads(Path(r['receipt']).read_text()) for r in selection['objects'] if r['member'] in ['lift_session.o','lift_overlay.o','runtime_lift.o']};rows=[]
for name in ['runtime_lift.o','lift_capture_context.o','lift_off_bench.o','r0v3_capture.o']:
 rec=templates[name if name in templates else 'lift_session.o'];source=rec['sources'][0];oldroot=source['local_path'][:-len(source['git_path'])].rstrip('/');cmd=[a.replace(oldroot,str(S)) for a in rec['command']];src=S/('runtime/switch/source/t2736/capture.cpp'if name=='r0v3_capture.o'else 'runtime/switch/source/'+name.replace('.o','.c'));obj=B/name;dep=B/(name+'.d');cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
 if name=='r0v3_capture.o':cmd[0]='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++';cmd=[x.replace('gnu11','gnu++23')for x in cmd];cmd+=['-std=gnu++23','-I'+str(S/'renderer/base133/layers/01')]
 probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(B/'probe.txt');p=subprocess.run(probe,capture_output=True,text=True);assert p.returncode==0,p.stderr[-3000:]
 deps=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).resolve().relative_to(S).as_posix(),str(Path(p).resolve()))for p in deps if Path(p).is_file() and Path(p).resolve().is_relative_to(S) and Path(p).resolve()!=src];gp=src.relative_to(S).as_posix();rp=O/(name+'.receipt.json')
 receipt,rc,stdout,stderr=compile_with_receipt(object_path=str(obj),object_name=name,receipt_path=str(rp),command=cmd,source_repo=str(R),source_commit=c,sources=[(gp,str(src))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(name+'.log')).write_text(stdout+stderr);assert rc==0,stderr[-3000:];assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in receipt['sources']+receipt['headers'])
 target=O/name;shutil.copyfile(obj,target);rows.append(dict(member=name,path=str(target),sha256=sha(target),receipt=str(rp),receipt_sha256=sha(rp),source_commit=c));print('PASS',name,sha(target),flush=True)
(O/'objects.json').write_text(json.dumps(dict(commit=c,objects=rows,scope='Switch objects only; real producer bank in producer/'),indent=2)+'\n')
