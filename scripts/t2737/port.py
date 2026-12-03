"""Port the 199 certified local FP flag removals onto effective accepted F4 sources."""
from pathlib import Path
import json,hashlib,re,difflib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2737';O.mkdir(exist_ok=True)
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
win=lambda p:Path(p.replace('/mnt/v/','V:/'))
m=read(R/'out/t2438-f4-thor/identity.json');cert=read(R/'out/t2382-fp-corpus-plan/census.json')['selected'];plan=read(R/'out/t2382-fp-corpus-plan/application-plan.json')
by={}
for s in cert:by.setdefault(s['unit'],[]).append(s)
rows=[];conflicts=[]
for obj,h in m['selected']['thor'].items():
 name=Path(obj).name;unit=Path(obj).stem
 if not unit.startswith('code_'):continue
 p=win(obj);assert sha(p)==h
 candidates=[p.parent/'final.s',p.with_suffix('.s'),R/'out/t2354-f41/sources'/(unit+'.s')]
 # Source selection is validated against effective object receipts in build phase.
 src=next((x for x in candidates if x.exists()),None);assert src,unit
 text=src.read_text();new=text;sites=[]
 refrow=next(r for r in plan['objects'] if r['member']==name)
 ref=Path(refrow['reference_source']);assert sha(ref)==refrow['source_sha256']
 old=ref.read_text()
 for s in by.get(unit,[]):
  pat=r'(    // 0x'+format(s['pc'],'x')+r':[^\n]*\n)(.*?)(?=    // 0x|\Z)'
  a=list(re.finditer(pat,old,re.S));b=list(re.finditer(pat,new,re.S));assert len(a)==len(b)==1,(unit,s)
  if a[0].group()!=b[0].group():
   conflicts.append(dict(unit=unit,pc=s['pc'],diff=''.join(difflib.unified_diff(a[0].group().splitlines(True),b[0].group().splitlines(True)))));continue
  block=b[0].group(2)
  for enabled,line in [(s['pf_removed'],'    cset w2, vs\n'),(s['pf_removed'],'    strb w2, [x6, #0x9c]\n'),(s['af_removed'],'    strb wzr, [x6, #0x9d]\n')]:
   if enabled:assert block.count(line)==1;(block:=block.replace(line,'',1))
  new=new[:b[0].start(2)]+block+new[b[0].end(2):];sites.append(s)
 rows.append(dict(member=name,object=str(p),object_sha256=h,source=str(src),source_sha256=sha(src),sites=sites,changed=new!=text))
 if new!=text:
  (O/'sources').mkdir(exist_ok=True);(O/'sources'/(unit+'.s')).write_text(new)
(O/'port.json').write_text(json.dumps(dict(task='T2737',base='F4-V1+T2592',base_commit='3b45eac5f4ad5e00436fb2296fb6a3b77791cdc2',rows=rows,conflicts=conflicts,certified=199,ported=sum(len(x['sites']) for x in rows),changed=sum(x['changed'] for x in rows)),indent=2))
print('PORT',sum(len(x['sites']) for x in rows),'changed',sum(x['changed'] for x in rows),'conflicts',len(conflicts))
for c in conflicts[:5]:print(c)
