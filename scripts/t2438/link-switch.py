"""Clean final Switch link: only T2423 rows[0] replaces T2425 code_124."""
from pathlib import Path
import json,hashlib,subprocess,shlex,os,shutil,datetime,argparse
p=argparse.ArgumentParser();p.add_argument('--reuse-linked-elf',action='store_true');args=p.parse_args()
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2438-f4-switch';F=R.parent/'build/t2438-f4';B=Path('/tmp/me1-build/t2438')
for p in [O,F,B]:p.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,name):
 with (O/name).open('w') as f:subprocess.run(cmd,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
base=R/'out/t2425-switch-prepared';b=read(base/'identity.json');recipe=R/'out/t2423-audio-order/replacement-recipe.json'
assert sha(recipe)==read(W/'metadata/tasks/T2423/verification.json')['replacement_recipe_sha256'];row=read(recipe)['rows'][0];assert row['name']=='code_124.o'
for x in [row,row['replaces']]:
 for k in ['source','object','compile_receipt']:assert sha(x[k])==x[k+'_sha256']
old={Path(p).name:(p,h) for p,h in b['inputs'].items()}['code_124.o'];assert old[1]==row['replaces']['object_sha256']
selected={p:h for p,h in b['inputs'].items() if p!=old[0]};selected[row['object']]=row['object_sha256'];assert len(selected)==537
for p,h in selected.items():assert sha(p)==h
corpus={Path(p).name:p for p in selected if Path(p).name.startswith('code_') or Path(p).name=='guest_modules_synth.o'};assert len(corpus)==466
rsp=O/'switch.rsp';rsp.write_text('\n'.join(corpus[n] for n in sorted(corpus))+'\n')
x=read(base/'link-command.json');cmd=x['command'];cmd=[('@'+str(rsp) if t.startswith('@') else '-Wl,-Map,'+str(F/'switch.map') if t.startswith('-Wl,-Map,') else t) for t in cmd];cmd[cmd.index('-o')+1]=str(F/'switch.elf');cmd.insert(1,'-Wl,-t')
expanded=[v for t in cmd for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])];assert {t for t in expanded if t.endswith(('.o','.a'))}==set(selected)
os.environ.update(x['env']);save('identity.json',dict(task='T2438',selected={'switch':selected},inputs=selected,preserved={p:h for p,h in b['inputs'].items() if p!=old[0]},commands={'switch':cmd},replaced=row,base_identity_sha256=sha(base/'identity.json')))
save('link-command.json',dict(command=cmd,env=x['env'],inputs=selected));
if not args.reuse_linked_elf:
 assert not (F/'switch.elf').exists(),'Clean output required'
 run(cmd,'link.log')
loads={l[5:].strip() for l in (F/'switch.map').read_text().splitlines() if l.startswith('LOAD ')};assert set(selected)<=loads;assert old[0] not in loads
for p,h in selected.items():assert sha(p)==h
run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(F/'switch.elf'),str(F/'switch-nx2.elf')],'patch-libgcc.log')
nro=F/'F4-ME1.nro';run(['/opt/devkitpro/tools/bin/elf2nro',str(F/'switch-nx2.elf'),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(F/'switch-nx2.elf')],'check_nro.log')
run(['python3',str(W/'scripts/t2431/check.py'),'--elf',str(F/'switch-nx2.elf'),'--map',str(F/'switch.map'),'--helper-archive','/opt/devkitpro/libounce/lib/libounce.a','--output',str(O/'dispatch-final.json')],'dispatch-final.log')
for n in ['switch.elf','switch-nx2.elf','switch.map','F4-ME1.nro']:shutil.copy2(F/n,O/n)
save('verification.json',dict(task='T2438',status='LINK_CHECK_NRO_DISPATCH_PASS_FINAL_REVIEW_ISA_PENDING',replaced=1,preserved=536,inputs=537,corpus=466,check_nro='PASS_STRUCTURAL',dispatch=read(O/'dispatch-final.json'),artifacts={n:dict(bytes=(O/n).stat().st_size,sha256=sha(O/n)) for n in ['switch.elf','switch-nx2.elf','switch.map','F4-ME1.nro']},optimization_accepted=False,limits=['Final single review and ISA binding pending','Inherited provenance gaps unchanged; no global provenance PASS','No Thor or FTP']))
print('PASS Switch clean link/check_nro/final dispatch; review and ISA pending')
