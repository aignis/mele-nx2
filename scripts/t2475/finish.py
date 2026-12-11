"""Reduce a bound F4/substep pair with the established THOR-2 reducer."""
from pathlib import Path
import subprocess,sys
W=Path(__file__).resolve().parents[2]
text=(W/'scripts/t2452/finish.py').read_text()
text=text.replace("default='t2438-thor2'","default='t2475-thor2'").replace("task='T2452'","task='T2475'").replace('fresh F3-AF control versus updated F4 candidate','fresh exact F4 control versus F5/5.1 substep candidate').replace("('F3-AF control',args.output+'/control')","('F4 control',args.output+'/control')").replace("('F4 final T2438',args.output+'/candidate')","('F5/5.1 substep',args.output+'/candidate')")
text=text.replace("for tid,identity in x['identity'].items():","for tid,thread in x['windows'][0]['threads'].items():\n  identity={k:thread[k] for k in ['role','guest_fn','slot']}")
exec(compile(text,str(W/'scripts/t2452/finish.py'),'exec'))
