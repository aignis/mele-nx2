from pathlib import Path
import subprocess,json,hashlib,tarfile,io,sys,os,shlex,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/('out/'+os.environ.get('ME1_DELIVERY_TASK','t2745'));O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();S=O/'source';S.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'runtime','scripts/t1987'])))as t:t.extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
T=Path('/tmp/me1-build/t2745');T.mkdir(parents=True,exist_ok=True)
os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
def run(cmd,path):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);path.write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr[-2000:]);return p

def finish(D,cmd,selected,name):
 D.mkdir(exist_ok=True);cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(D/'switch.elf');cmd=[('-Wl,-Map,'+str(D/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 for p,h in selected.items():assert sha(p)==h,p
 (D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');(D/'identity.json').write_text(json.dumps(dict(task='T2745',commit=C,base='3b45eac5f4ad5e00436fb2296fb6a3b77791cdc2',selected=selected,command=cmd,coverage='PARTIAL_DIAGNOSTIC; inherited objects conserved by hash only; review/ISA pending'),indent=2))
 run(cmd,D/'link.log');print(name,'LINK PASS',flush=True)
 initial=read(D/'identity.json');(D/'identity.initial.json').write_text(json.dumps(initial,indent=2))
 loads=[l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'];initial['selected']={p:sha(p)for p in loads};initial['toolchain']={'path':cmd[0],'sha256':sha(cmd[0])};initial['producer_check']='See out/t2745/review.json; new object hashes must match producer receipts';(D/'identity.json').write_text(json.dumps(initial,indent=2))
 run(['python3',W/'scripts/patch_replay_libgcc.py',D/'switch.elf',D/'switch-nx2.elf'],D/'patch.log')
 nacp=R/'out/t2643/F4.nacp';run(['/opt/devkitpro/tools/bin/elf2nro',D/'switch-nx2.elf',D/(name+'.nro'),'--nacp='+str(nacp)],D/'elf2nro.log')
 run(['python3',W/'scripts/check_nro.py',D/(name+'.nro'),D/'switch-nx2.elf'],D/'check_nro.log')
 (D/'verification.json').write_text(json.dumps(dict(status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [D/'switch.elf',D/'switch-nx2.elf',D/(name+'.nro')]}),indent=2));print(name,'CHECK_NRO PASS',flush=True)

mode=sys.argv[1]
if mode=='relink-calibration':
 D=O/'calibration';b=read(D/'identity.json');cmd=b['command'];added=[x for x in cmd if '/out/t2734/'in x and x.endswith('.o')];cmd=[x for x in cmd if x not in added];cmd[1:1]=added;finish(D,cmd,b['selected'],'T2745-calibration')
elif mode=='calibration':
 replacements={};B=read(R/'out/t2643/identity.json');selected=B['selected']['switch'].copy()
 # accepted viewport source matches integration; no rejected T2698 archive.
 for n in ['runtime_lift','lift_hle_io','lift_overlay']:
  gp='runtime/switch/source/'+n+'.c';obj=T/(n+'.o');dep=T/(n+'.d');rec=read(R/('out/t2309-f3/'+n+'.o.receipt.json'));cmd=rec['command'];cmd=[x.replace(str(R/'out/t2309-f3/source'),str(S))for x in cmd if not x.startswith('-I/tmp/') and x!='-Ibuild-133-savedata-names-ME1'];cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
  probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(T/'deps');run(probe,O/(n+'-deps.log'))
  paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in paths if Path(p).is_file() and Path(p).is_relative_to(S) and Path(p)!=S/gp]
  receipt,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/(n+'.receipt.json')),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/(n+'.log')).write_text(out+err);assert rc==0,err;shutil.copy2(obj,O/obj.name)
  old=next(p for p in selected if p.endswith('/'+n+'.o'));replacements[old]=str(O/obj.name)
 for old,new in replacements.items():del selected[old];selected[new]=sha(new)
 cmd=[replacements.get(x,x)for x in B['commands']['switch']]
 for n in ['lift_calibration','lift_calibration_switch']:
  p=R/('out/t2734/'+n+'.o');cmd.insert(1,str(p));selected[str(p)]=sha(p)
 finish(O/'calibration',cmd,selected,'T2745-calibration')
elif mode=='temporal':
 B=read(R/'out/t2643/identity.json');selected=B['selected']['switch'].copy();old=next(p for p in selected if p.endswith('/libvideocore-f2.a'));D=O/'t2736';D.mkdir(exist_ok=True);lib=D/'libvideocore-t2736.a';shutil.copy2(old,lib)
 rows=read(R/'out/t2736/objects.json')['objects']
 for row in rows:
  assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256']
 run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',lib,*[r['path'] for r in rows]],D/'archive.log');del selected[old];selected[str(lib)]=sha(lib)
 cmd=[str(lib)if x==old else x for x in B['commands']['switch']];finish(D,cmd,selected,'T2745-temporal')
else:
 for task in ['t2715','t2731']:
  D=O/task;B=read(R/'out/132-cpu-memory-probe-prepared/link-command.json');cmd=B['command'];cmd=[str(R/('out/'+os.environ.get('ME1_PROBE_INPUT_ROOT','')+('/'if os.environ.get('ME1_PROBE_INPUT_ROOT')else '')+task+'/main.o'))if x.endswith('/main132.o')else str(R/('out/'+os.environ.get('ME1_PROBE_INPUT_ROOT','')+('/'if os.environ.get('ME1_PROBE_INPUT_ROOT')else '')+task+'/drv0.o'))if x.endswith('/probe132.o')else str(R/'out/t2602/driver/lib/libouncevk.a')if x=='-lvulkan'else x for x in cmd]
  selected={x:sha(x)for x in cmd if Path(x).is_file()};finish(D,cmd,selected,'T2745-'+task)

