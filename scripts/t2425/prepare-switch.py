"""Prepare Switch inputs only; no linking or device access, including with a future recipe."""
from pathlib import Path
import argparse,json,hashlib,shlex,struct,shutil,sys,datetime
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2')
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--code139-recipe');args=p.parse_args();O=Path(args.output);O.mkdir(parents=True,exist_ok=False)
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
base=R/'out/t2352-f4-ready/identity.json';b=read(base);t=read(R/'out/t2414-f4-thor/identity.json');manifest=read(R/'out/t2354-f41/delivery-manifest.json')
corpus={Path(p).name:dict(path=p,sha256=h) for p,h in t['selected']['thor'].items() if Path(p).name.startswith('code_') or Path(p).name=='guest_modules_synth.o'}
assert len(corpus)==466 and set(corpus)=={r['member'] for r in manifest['targets']['switch']['objects']}
# T2354 proved target assembler equivalence for all 466 original objects; changes remain pure guest assembly.
sw={r['member']:r for r in manifest['targets']['switch']['objects']};th={r['member']:r for r in manifest['targets']['thor']['objects']}
assert all(sw[n]['sha256']==th[n]['sha256'] for n in sw)
for target in ['switch','thor']:
 for r in manifest['targets'][target]['objects']:assert sha(r['path'])==r['sha256']
# Preserve soft-TLS Switch dispatch and every non-corpus reference input.
support=manifest['targets']['switch']['support'][0];assert sha(support['path'])==support['sha256']
cr=read(support['compiler_receipt']);assert '-mtp=soft' in cr['command'] and cr['object']['sha256']==support['sha256']
assert sha(support['compiler_receipt'])==support['compiler_receipt_sha256']
assert support['source_sha256']==manifest['targets']['thor']['support'][0]['source_sha256']
pending=dict(task='T2416',member='code_139.o',current=corpus['code_139.o'],expected='Replace only code_139 using new compilation and recipe receipts; adds 13 pending acquires',blocks=['definitive_link','candidate_review'])
if args.code139_recipe:
 recipe=read(args.code139_recipe);assert len(recipe['rows'])==1;row=recipe['rows'][0];assert row['name']=='code_139.o'
 assert row['replaces']['object_sha256']==corpus['code_139.o']['sha256'],'Recipe must bind directly to current T2412 object; reconcile intermediate predecessor explicitly'
 for k in ['source','object','compile_receipt']:assert sha(row[k])==row[k+'_sha256']
 rc=read(row['compile_receipt']);assert rc['compile_returncode']==0 and rc['object']['sha256']==row['object_sha256']
 corpus['code_139.o']=dict(path=row['object'],sha256=row['object_sha256']);pending.update(status='INPUT_RECEIVED_NOT_LINKED',recipe_sha256=sha(args.code139_recipe),replacement=corpus['code_139.o'])
else:pending['status']='PENDING_OBJECT'
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
for row in corpus.values():
 assert sha(row['path'])==row['sha256'];data=Path(row['path']).read_bytes();assert data[:8]==b'\x7fELF\x02\x01\x01\x00' and struct.unpack_from('<HH',data,16)==(1,183)
require([r['path'] for r in corpus.values()])
frozen=b['selected']['switch'];old_names={Path(path).name:path for path in frozen};assert len(old_names)==len(frozen)
for path,h in frozen.items():assert sha(path)==h
old_corpus={old_names[n] for n in corpus};old_dispatch=[p for p in frozen if Path(p).name in ['dispatch_gen.o','switch-dispatch_gen.o']];assert len(old_dispatch)==1
preserved={path:h for path,h in frozen.items() if path not in old_corpus and path not in old_dispatch}
selected=dict(preserved);selected.update({r['path']:r['sha256'] for r in corpus.values()});selected[support['path']]=support['sha256']
assert len(selected)==len(frozen)
rsp=O/'switch.rsp';rsp.write_text('\n'.join(corpus[n]['path'] for n in sorted(corpus))+'\n')
cmd=[];response=0;dispatch=0
for tok in b['commands']['switch']:
 if tok.startswith('@'):tok='@'+str(rsp);response+=1
 elif tok==old_dispatch[0]:tok=support['path'];dispatch+=1
 elif tok.startswith('-Wl,-Map'):tok='-Wl,-Map,'+str(R.parent/'build/t2425-f4/switch.map')
 cmd.append(tok)
assert response==dispatch==1
cmd[cmd.index('-o')+1]=str(R.parent/'build/t2425-f4/switch.elf')
expanded=[v for tok in cmd for v in (shlex.split(Path(tok[1:]).read_text()) if tok.startswith('@') else [tok])]
assert {v for v in expanded if v.endswith(('.o','.a'))}==set(selected)
pending['blocks']=[]
save('pending-code139.json',pending)
save('pending-audio.json',dict(status='PENDING_QUEUED_AUDIO_CORRECTION',blocks=['definitive_link','NRO_delivery']))
save('link-command.json',dict(command=cmd,env=read(R/'out/t2330-af/link-command.json')['env'],status='PREPARED_NOT_EXECUTED',definitive_link_authorized=False,output_policy='Final ELF/map in build/t2425-f4; promote after final gates'))
save('identity.json',dict(task='T2425',status='INPUTS_READY_FINAL_LINK_RESERVED_FOR_AUDIO',inputs=selected,preserved_reference=preserved,corpus=corpus,dispatch=support,reference_identity_sha256=sha(base),reference_T2414_sha256=sha(R/'out/t2414-f4-thor/identity.json'),response_sha256=sha(rsp),pending=pending,forbidden_changes=['3.2 corpus','bridge telemetry','runtime delta'],device_access=False))
save('verification.json',dict(task='T2425',status='PASS_PREPARATION_ONLY',corpus=466,reference_inputs_preserved=len(preserved),total_inputs=len(selected),dispatch='T2354_SWITCH_SOFT_TLS',pending=pending,link='NOT_RUN',review='NOT_REQUESTED_AUDIO_PENDING',Thor='NOT_RUN',FTP='NOT_USED',response_sha256=sha(rsp),space_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
print('PASS inputs, response and reference runtime preserved; no link; code_139 slot prepared')
