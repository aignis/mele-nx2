from pathlib import Path
import subprocess,json,hashlib,tarfile,io,sys,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3117';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3117');S=B/'source';S.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip()
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'runtime/switch/source','scripts/t1987']))) as t:t.extractall(S,filter='data')
units=[]
for name,template in [('lift_calibration.o','t3024/lift_calibration.receipt.json'),('lift_calibration_switch.o','t2763/lift_calibration_switch.receipt.json')]:
 old=json.loads((R/'out'/template).read_text());cmd=old['command'];src=S/'runtime/switch/source'/name.replace('.o','.c')
 cmd=[('-I'+str(S/'runtime/switch/source') if x.startswith('-I/mnt/v/masseffect/me1-sw2/out/') and not x.endswith('/t2734') else x) for x in cmd]
 for flag,value in [('-c',str(src)),('-o',str(B/name)),('-MF',str(B/(name+'.d')))]:cmd[cmd.index(flag)+1]=value
 units.append(dict(unit=name,command=cmd))
(O/'recipe.json').write_text(json.dumps(dict(task='T3117',source_repo=str(R),source_commit=C,units=units),indent=2))
s=(W/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t3117').replace('/tmp/me1-build/t2538',str(B));exec(compile(s,'targeted-build','exec'),{})
# Reuse T3115 results only after verifying identical production sources and fixture.
q=json.loads((R/'out/t3115/receipt.json').read_text())
for p,h in q['sources'].items():
 a=subprocess.check_output(G+['show','77a42e24:'+p]);b=subprocess.check_output(G+['show',C+':'+p]);assert a==b,p
 assert h in [hashlib.sha256(a).hexdigest(),hashlib.sha256(a.replace(bytes([13,10]),bytes([10])).replace(bytes([10]),bytes([13,10]))).hexdigest()],p
(O/'qemu-reused.json').write_text(json.dumps(dict(task='T3117',reused='out/t3115/receipt.json',receipt_sha256=hashlib.sha256((R/'out/t3115/receipt.json').read_bytes()).hexdigest(),status='PASS_IDENTICAL_SOURCES',sources=q['sources']),indent=2))
s=(W/'scripts/t3064/compose.py').read_text().split('producer=read(')[0].replace('t3064','t3117').replace('T3064','T3117');exec(compile(s,'clean-link','exec'))
base=read(R/'out/t3024/identity.json');selected=base['selected'].copy();changes={};rows=read(O/'objects.json')['objects']
for row in rows:
 old=next(p for p in selected if p.endswith('/'+row['member']));assert sha(old)==selected[old];changes[old]=row['path'];del selected[old];selected[row['path']]=row['sha256']
(O/'delta.json').write_text(json.dumps(dict(base='out/t3024/identity.json',base_sha256=sha(R/'out/t3024/identity.json'),changes=changes,objects=rows,inherited=[dict(path=p,sha256=h,coverage='conserved by hash, source-object not accredited') for p,h in selected.items() if p not in changes.values()],marker='Inherited lift_overlay.o unchanged from T3024; switch activation unchanged by delta'),indent=2))
finish(O,[changes.get(p,p) for p in base['command']],selected,'T3117-calibration-pawn')
(O/'receipt.json').write_text(json.dumps(dict(task='T3117',source_commit=C,status='LOCAL_GATES_PASS_REVIEW_ISA_PENDING',base='out/t3024/identity.json',delta='77a42e24faa186e713bc96e6196268901da8661b',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [O/'switch.elf',O/'switch-nx2.elf',O/'switch.map',O/'T3117-calibration-pawn.nro']},objects=rows,qemu='out/t3117/qemu-reused.json',limits=['PARTIAL_DIAGNOSTIC: inherited source-object provenance incomplete','Independent review and ISA pending','No FTP; current physical batch unchanged']),indent=2))




