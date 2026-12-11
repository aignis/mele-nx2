import json,re,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3401'
r=json.loads((O/'evidence.json').read_text());sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch'];hits=[]
for p in sel:
 if re.search(r'code_\d+\.o$',p):
  rel=subprocess.check_output(['aarch64-linux-gnu-objdump','-r',p],text=True)
  n=len(re.findall(r'R_AARCH64_CALL26\s+lift_spin_yield_asm',rel))
  if n:hits.append(dict(path=p,calls=n))
r['selected_corpus_spin_relocations']=hits
for x in r['selected']:
 if 'code_' in x['path']:
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',x['path']],text=True)
  for row in r['sites']:
   if 'code_%03d.o'%row['chunk'] not in x['path']:continue
   m=re.search(r'(?m)^[0-9a-f]+ <'+row['function']+r'>:',dis);assert m
   end=re.search(r'(?m)^[0-9a-f]+ <_fn_',dis[m.end():]);body=dis[m.start():m.end()+end.start() if end else len(dis)]
   Path(row['disassembly']).write_text(body)
   row['object_spin_calls']=len(re.findall(r'R_AARCH64_CALL26\s+lift_spin_yield_asm',body))
   row['object_ordering_counts']={op:len(re.findall(r'\b'+op+r'\b',body)) for op in ('ldapr','ldaprb','stlr','stlrb','dmb')}
(O/'evidence.json').write_text(json.dumps(r,indent=2)+'\n')
print('selected corpus spin objects',len(hits),'calls',sum(x['calls'] for x in hits))
for x in r['sites']:print(x['pc'],x['object_spin_calls'],x['object_ordering_counts'],x['detector_component_sites'])
