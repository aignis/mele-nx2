"""Count actual emitted instruction reductions at every SkipFlags site, per chunk."""
import argparse,collections,json,re
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('evaluation',type=Path);a=p.parse_args();base=a.evaluation
fnpat=re.compile(r'^_fn_0x([0-9a-f]+):$');pcpat=re.compile(r'^    // 0x([0-9a-f]+):')
def segments(file,wanted):
 result={};fn=None;key=None;ops=[]
 def save():
  if key in wanted:result[key]=ops.copy()
 for line in file.read_text().splitlines():
  m=fnpat.match(line)
  if m:save();key=None;fn=m[1];ops=[];continue
  m=pcpat.match(line)
  if m:save();key=(fn,m[1]);ops=[];continue
  if key in wanted:
   t=line.strip()
   if t and not t.startswith(('.', '//')) and not t.endswith(':'):
    # Label IDs shift as flag calculations are removed. Compare real mnemonics
    # and operands after normalizing local symbol suffixes, never comments alone.
    ops.append(re.sub(r'\bL_[A-Za-z0-9_]+','LOCAL',t.split('//')[0].strip()))
 save();return result
rows=[];total=0;not_reduced=[]
for report in sorted((base/'on/emitted').glob('*/relift.json')):
 info=json.loads(report.read_text());name=report.parent.name
 wanted={(s['function'][2:],s['address'][2:]) for s in info['skip_flags_sites']}
 on=segments(report.parent/(name+'.s'),wanted);off=segments(base/'off/emitted'/name/(name+'.s'),wanted)
 assert on.keys()==off.keys()==wanted,(name,len(wanted),len(on),len(off))
 reduced=0;unchanged=0;equal_length=0
 for key in wanted:
  if len(on[key])<len(off[key]):reduced+=1
  elif on[key]==off[key]:unchanged+=1;not_reduced.append({'chunk':name,'site':key,'kind':'identical'})
  else:equal_length+=1;not_reduced.append({'chunk':name,'site':key,'kind':'non-shortening','on':on[key],'off':off[key]})
 total+=len(wanted);rows.append({'chunk':name,'marked_sites':info['skip_flags_count'],'unique_sites':len(wanted),'actual_instruction_reductions':reduced,'identical_sites':unchanged,'other_sites':equal_length})
result={'scope':'static omission verification at every marked first-producer instruction segment; execution coverage reported separately','chunks':len(rows),'unique_skip_sites':total,'reduced_sites':sum(r['actual_instruction_reductions'] for r in rows),'not_reduced':not_reduced,'rows':rows}
(base/'actual-omissions.json').write_text(json.dumps(result,indent=2)+'\n');print('ACTUAL_FLAG_OMISSIONS',total,result['reduced_sites'],'nonreducing',len(not_reduced))
