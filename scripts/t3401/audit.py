"""Read-only selected-object spin coverage; no compilation or corpus writes."""
import sys,json,re,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools'))
from rewrite_spin_yield import rewrite,STUB
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3401';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
sel=json.loads((R/'out/t3264/link-selection.json').read_text())['selected']['switch']
selected=[]
for p,h in sel.items():
 if any(n in p for n in ('code_124.o','code_135.o','lift_spin_yield.o','lift_threads.o')):
  assert sha(Path(p))==h
  selected.append(dict(path=p,sha256=h))
print(json.dumps(selected,indent=2))
chunks={124:R/'out/t2423-audio-order/code_124.s',135:R/'out/t2354-f41/sources/code_135.s'}
pcs=[s['pc'] for s in json.loads((R/'out/t2423-audio-order/delta.json').read_text())['sites']]+['0x6a29b8']
rows=[];excerpts=[]
for chunk,source in chunks.items():
 text=source.read_text(); clean=text.replace(STUB,''); _,sites=rewrite(clean)
 funcs=list(re.finditer(r'(?m)^_fn_(0x[0-9a-f]+):',text))
 obj=next(x['path'] for x in selected if x['path'].endswith('code_%03d.o'%chunk))
 for pc in pcs:
  m=re.search(r'(?m)^\s*// '+pc+r':[^\n]*',text)
  if not m:continue
  f=max((f for f in funcs if f.start()<m.start()),key=lambda f:f.start())
  end=next((x.start() for x in funcs if x.start()>f.start()),len(text)); body=text[f.start():end]
  symbol='_fn_'+f[1]
  ticks=[]
  for tick in re.finditer(r'bl lift_spin_yield_asm',body):
   pre=body[:tick.start()]; comments=re.findall(r'// (0x[0-9a-f]+): ([^\n]*)',pre)
   labels=re.findall(r'(?m)^([^\s:]+):',pre)
   ticks.append(dict(previous_guest=comments[-1] if comments else None,label=labels[-1] if labels else None))
  block=text[m.start():text.find('    // 0x',m.end())]
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr','--disassemble='+symbol,obj],text=True)
  (O/(symbol+'.dis')).write_text(dis)
  rows.append(dict(pc=pc,chunk=chunk,function=symbol,source=str(source),source_sha256=sha(source),instruction=block.strip(),function_ticks=ticks,detector_component_sites=[s for s in sites if any(f[1][2:] in l for l in s['component_labels'])],disassembly=str(O/(symbol+'.dis'))))
  if symbol not in [x[0] for x in excerpts]:excerpts.append((symbol,body))
(O/'functions.txt').write_text('\n'.join(n+'\n'+b for n,b in excerpts))
for x in selected:
 if 'lift_' in x['path']:
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',x['path']],text=True)
  (O/(Path(x['path']).stem+'.dis')).write_text(dis)
r=dict(task='T3401',selected=selected,sites=rows,limits=['Static selected-object analysis; no physical weak-memory guarantee','Detector rerun describes syntax, existing ticks and selected object disassembly are recorded separately'])
(O/'evidence.json').write_text(json.dumps(r,indent=2)+'\n')
for row in rows:print(row['pc'],row['function'],'ticks',row['function_ticks'])
