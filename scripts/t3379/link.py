"""Clean isolated T3359 Switch link over T3264; preserve the complete renderer and 100s OFF harness."""
import hashlib,json,subprocess,shlex,os,copy,shutil
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3379';B=Path('/mnt/v/masseffect/build/t3379');B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')];E1='16b609c7d7fee0d67635f33405912dbb59abbf4e'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
base=read(R/'out/t3264/link-selection.json');d=copy.deepcopy(base);handoff=read(R/'out/t3359/switch-objects.json');assert handoff['control_sha256']==sha(R/'out/t3264/T3264-OFF-ME1.nro')
assert {r['name']for r in handoff['objects']}=={'lift_threads','sw_libc_shims'}
replacements={};checks=[]
for row in handoff['objects']:
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256'];rec=read(row['receipt']);assert rec['compile_returncode']==0 and rec['object']['sha256']==row['sha256'];assert '-D__SWITCH__'in rec['command'] and '-DME1_HOST_BENCH'not in rec['command']
 source_checks=[]
 for x in rec['sources']+rec['headers']:
  blob=subprocess.check_output(G+['show',x['commit']+':'+x['git_path']]);actual=hashlib.sha256(blob).hexdigest();assert actual==x['git_blob_sha256']==x['sha256_before']==x['sha256_after'];assert hashlib.sha256(subprocess.check_output(G+['show',E1+':'+x['git_path']])).hexdigest()==actual
  source_checks.append(dict(path=x['git_path'],commit=x['commit'],sha256=actual))
 member=row['name']+'.o';old=next(p for p in d['selected']['switch']if Path(p).name==member);replacements[old]=row['path'];del d['selected']['switch'][old];d['selected']['switch'][row['path']]=row['sha256'];d['objects']=[x for x in d['objects']if x['member']!=member]+[dict(row,member=member,source_commit=rec['sources'][0]['commit'])];checks.append(dict(member=member,old=old,new=row['path'],sha256=row['sha256'],receipt=row['receipt'],source_headers=source_checks))
assert len(replacements)==2 and d['archive']==base['archive']
unchanged={p:h for p,h in base['selected']['switch'].items()if p not in replacements};assert all(d['selected']['switch'][p]==h for p,h in unchanged.items())
for p,h in d['selected']['switch'].items():assert sha(p)==h,p
cmd=[replacements.get(a,a)for a in base['commands']['switch']];cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if a.startswith('-Wl,-Map,')else a)for a in cmd]
d['commands']['switch']=cmd;d['base_source_commit']=base['source_commit'];d['source_commit']=E1;d['T3379_delta']=checks
(O/'link-selection.json').write_text(json.dumps(d,indent=2)+'\n');(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
p=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(d['selected']['switch'])<=loads and not set(replacements)&loads
s=(W/'scripts/t3232/package.py').read_text().replace('t3232','t3379').replace('T3158-T3232-ME1.nro','T3379-N11-ME1.nro');exec(compile(s,'T3379 package','exec'),dict(__file__=str(W/'scripts/t3379/link.py')))
r=read(O/'delivery.json');r.update(task='T3379',status='PASS_LINK_CHECK_NRO_PENDING_IME_PAIRS_REVIEW_ISA',upload_allowed=False,e1_commit=E1,base_control_sha256=handoff['control_sha256'],unchanged_inputs=len(unchanged),changed_inputs=checks,renderer_unchanged=True,autobench_unchanged=True,qemu='E1 directed bank PASS; control autobench QEMU retained; whole-game IME pending',pending=['IME','eight Thor pairs','independent review','incremental ISA'],handoff_sha256=sha(R/'out/t3359/switch-objects.json'))
(O/'delivery.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS isolated link/check_nro; unchanged',len(unchanged),'changed',len(checks),'UPLOAD BLOCKED',flush=True)
