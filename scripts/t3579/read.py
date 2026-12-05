"""Read T3567 events from collected terminal.log. No build, FTP or physical attribution.
Example (Ubuntu): python3 scripts/t3579/read.py RUN --elf out/t3573/switch.elf
Uses the T3562 anchor relocation and devkitA64 nm/addr2line convention.
"""
import argparse,hashlib,json,re,subprocess
from pathlib import Path
EVENTS={'mutex_failure','mutex_state','mutex_frame','mutex_trace_end'}
def parse(path):
 p=Path(path);p=p/'terminal.log' if p.is_dir() else p
 rows=[]
 for n,line in enumerate(p.read_text(errors='replace').splitlines(),1):
  head,sep,payload=line.partition(' payload=')
  h=dict(re.findall(r'(\w+)=([^ ]+)',head))
  if h.get('event') not in EVENTS:continue
  # Payload a/b/c/d hold arbitration data; header result is unrelated HLE context.
  v={k:int(x,0) for k,x in re.findall(r'\b([abcd])=(0x[0-9a-fA-F]+|[0-9]+)',payload)}
  rows.append(dict(line=n,header=h,values=v))
 groups=[];group=None
 for row in rows:
  h=row['header'];v=row['values'];event=h['event'];key=tuple(h.get(k) for k in ('build','run','tid'))
  if event=='mutex_failure':
   group=dict(identity=dict(zip(('build','run','tid'),key)),result=v.get('a'),mutex=v.get('b'),owner=v.get('c'),requester=v.get('d'),frames=[],missing=[],source_line=row['line'],anchor=h.get('anchor'));groups.append(group)
  if group is None or tuple(group['identity'].values())!=key:continue
  if h.get('truncated')!='0':group['missing'].append('record truncation status: line '+str(row['line']))
  if event=='mutex_state':group.update(state=v.get('a'),state_valid=v.get('b'),captured_tid=v.get('c'),caller=v.get('d'))
  if event=='mutex_frame':group['frames'].append(dict(index=v.get('a'),fp=v.get('b'),lr=v.get('c')))
  if event=='mutex_trace_end':group.update(frame_count=v.get('a'),stop=v.get('b'),frame_limit=v.get('c'))
 for g in groups:
  for k in ('result','mutex','owner','requester','state','state_valid','captured_tid','caller','anchor','frame_count','stop','frame_limit'):
   if g.get(k) is None:g['missing'].append(k)
  if g.get('state_valid')==0:g['missing'].append('mutex state unreadable')
  if [f['index'] for f in g['frames']]!=list(range(g.get('frame_count') or 0)):g['missing'].append('frame sequence/count mismatch')
  if any(f.get('fp') is None or f.get('lr') is None for f in g['frames']):g['missing'].append('incomplete frame')
  if str(g.get('captured_tid'))!=g['identity'].get('tid'):g['missing'].append('captured/header TID mismatch')
  g['trace_limit']='Bounded frame-pointer trace; stop=1 unreadable/unaligned, 2 nonascending or >1MiB step, 0 limit reached. No complete backtrace claim.'
 return dict(file=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),events=len(rows),failures=groups,missing=[] if groups else ['mutex_failure absent: no captured arbitration failure; does not establish absence of crash'],physical_cause='UNKNOWN')
def symbolize(result,elf,prefix):
 nm=subprocess.check_output([prefix+'nm','-n',str(elf)],text=True)
 m=re.search(r'^([0-9a-f]+) T lift_terminal_record$',nm,re.M)
 if not m:raise ValueError('ELF missing terminal anchor')
 for g in result['failures']:
  if g.get('anchor') is None:continue
  base=int(g['anchor'],0)-int(m[1],16);g['load_base']=hex(base);g['symbolication']=[]
  for label,address in [('caller',g.get('caller'))]+[('frame_'+str(f['index']),f.get('lr')) for f in g['frames']]:
   if address is None or address<base+4:continue
   pc=address-base
   text=subprocess.check_output([prefix+'addr2line','-C','-f','-e',str(elf),hex(pc),hex(pc-4)],text=True)
   g['symbolication'].append(dict(label=label,address=hex(address),elf_pc=hex(pc),return_and_callsite=text.strip()))
 result['elf']=dict(path=str(elf),sha256=hashlib.sha256(Path(elf).read_bytes()).hexdigest())
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('run',type=Path);ap.add_argument('--elf',type=Path);ap.add_argument('--tool-prefix',default='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-');ap.add_argument('--out',type=Path);a=ap.parse_args();r=parse(a.run)
 if a.elf:symbolize(r,a.elf,a.tool_prefix)
 text=json.dumps(r,indent=2)
 if a.out:a.out.write_text(text+'\n')
 print(text)
if __name__=='__main__':main()
