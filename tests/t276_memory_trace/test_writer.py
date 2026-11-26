from pathlib import Path
import subprocess,tempfile,json,re
R=Path(__file__).resolve().parents[2];T=Path(__file__).parent;O=R/'out/t276';E=T/'evidence';S=R/'runtime/switch/source'
p=subprocess.run(['gcc','-O2','-I'+str(S),str(T/'writer.c'),str(S/'lift_session.c'),'-o',str(O/'writer')],capture_output=True,text=True);assert p.returncode==0,p.stderr
rows=[]
for mode in ['success','oom','abort']:
 d=Path(tempfile.mkdtemp(prefix=mode+'-',dir=O));p=subprocess.run([str(O/'writer'),str(d),mode],cwd=d,capture_output=True,text=True);f=next(d.rglob('emergency.log'));text=f.read_text();events=[dict(re.findall(r'(\w+)=(\S+)',l)) for l in text.splitlines() if l.startswith('MEM ')];assert events and events[0]['phase']=='before'
 if mode=='abort':assert p.returncode!=0 and len(events)==1
 else:
  assert p.returncode==0,p.stderr;after=next(x for x in events if x['phase']=='after' and x['id']==events[0]['id']);assert (int(after['result'])<0)==(mode=='oom')
  assert after['request_valid']=='0' and events[0]['result_valid']=='0'
  if mode=='success':assert events[1]['parent']==events[0]['id']
 (E/(mode+'.log')).write_text(text)
 rows.append(dict(mode=mode,returncode=p.returncode,events=len(events),cost=p.stdout.strip()))
(E/'writer-results.json').write_text(json.dumps(dict(status='PASS',scope='writer contract only; CPU malloc test. Runtime allocation hooks and GPU bank pending inventory. Cost is native WSL ext4, not Switch SD.',cases=rows),indent=2))
print(json.dumps(rows,indent=2))
