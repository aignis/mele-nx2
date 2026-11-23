"""Classify archived combined-candidate partial logs as CPU progress only, never visuals."""
import argparse,json,re
from pathlib import Path

def validate(text,build):
 def one(pattern):
  m=list(re.finditer(pattern,text,re.M))
  if len(m)!=1:raise ValueError('missing/duplicate '+pattern)
  return m[0]
 boot=one(r'^COMBINED_BOOT build='+re.escape(build)+r' entry=0x80 visual=unverified$')
 init=one(r'^COMBINED_INIT_MAIN build='+re.escape(build)+r'$')
 thread=one(r'^COMBINED_RUNTIME_THREAD build='+re.escape(build)+r'$')
 ctx=one(r'^COMBINED_CONTEXT build='+re.escape(build)+r' same_main=1 cpu=0x[0-9a-f]+ quota=1000$')
 if not boot.start()<init.start()<thread.start()<ctx.start():raise ValueError('startup/context order')
 if 'COMBINED_CONTEXT_FAIL' in text or re.search(r'\b(?:FAIL|ERROR|UNMAPPED)\b',text):raise ValueError('concrete failure in partial log')
 if any(x!=build for x in re.findall(r'^COMBINED_\S+ build=(\S+)',text,re.M)):raise ValueError('mixed build IDs')
 rows=[tuple(map(int,x)) for x in re.findall(r'^COMBINED_PROGRESS build='+re.escape(build)+r' hle=(\d+) switches=(\d+) submitflip=(\d+) visual=unverified$',text,re.M)]
 if not rows or not any(h>0 and s>0 and f>0 for h,s,f in rows):raise ValueError('missing HLE/fiber/SubmitFlip progress')
 if any(any(b<a for a,b in zip(prev,cur)) for prev,cur in zip(rows,rows[1:])):raise ValueError('counter regression / concatenated runs')
 return {'status':'CPU_PROGRESS_ONLY','build':build,'samples':len(rows),'max_hle':max(x[0] for x in rows),'max_switches':max(x[1] for x in rows),'max_submitflip':max(x[2] for x in rows),'visual':'unverified','scope':'partial-log CPU milestones; neither closure nor representative frames/menu'}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('partial',type=Path);p.add_argument('--build-id',required=True);a=p.parse_args()
 try:print(json.dumps(validate(a.partial.read_text(errors='replace'),a.build_id)))
 except ValueError as e:p.exit(1,'COMBINED_LOG_FAIL '+str(e)+'\n')
