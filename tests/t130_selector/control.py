from pathlib import Path
import os,sys,time,json
bank=Path(os.environ.get('T130_BANK','/home/icasula/e3-t130-bank'));action=sys.argv[1]
if action=='capture':name='capture.once';value=1
elif action=='pad':name='pad.once';value=int(sys.argv[2],0);assert 0<=value<=0x7fffffff
else:raise SystemExit('capture | pad MASK')
target=bank/'control'/name;assert not target.exists(),'Previous request has not been consumed'
tmp=target.with_suffix('.tmp');tmp.write_text(f'{value:x}\n');tmp.replace(target)
row=dict(unix=time.time(),action=action,file=str(target),value=hex(value));print(row)
with (bank/'controls.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
