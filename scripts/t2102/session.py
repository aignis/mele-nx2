import pathlib,subprocess,json
R=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/wt-e2-fixed');B=pathlib.Path('/tmp/me1-build/t2102');O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2102-linux');D=O/'sessions';D.mkdir(exist_ok=True)
cmd=['gcc','-O2','-ffunction-sections','-fdata-sections','-I'+str(R/'runtime/switch/source'),'-I'+str(R/'runtime/switch/profiler'),str(R/'scripts/t2102/session.c'),str(R/'runtime/switch/source/lift_session.c'),'-Wl,--gc-sections','-Wl,-Map='+str(O/'session.map'),'-o',str(B/'session')];rows=[]
for i,c in enumerate([cmd,[str(B/'session'),str(D)]]):
 p=subprocess.run(c,capture_output=True,text=True,timeout=60);(O/f'session-{i}.log').write_text(p.stdout+p.stderr);rows.append(dict(command=c,rc=p.returncode));print(i,p.returncode,p.stdout[-300:],p.stderr[-1200:]);
 if p.returncode:break
fallback=cmd.copy();fallback.insert(1,'-DT2102_UNRESERVED');fallback[fallback.index('-o')+1]=str(B/'session-unreserved');p=subprocess.run(fallback,capture_output=True,text=True,timeout=60);(O/'session-unreserved-link.log').write_text(p.stdout+p.stderr);print('UNRESERVED_LINK',p.returncode)
if not p.returncode:
 q=subprocess.run([str(B/'session-unreserved')],capture_output=True,text=True,timeout=60);(O/'session-unreserved-run.log').write_text(q.stdout+q.stderr);print(q.returncode,q.stdout)
(O/'session.json').write_text(json.dumps(dict(commands=rows,status='PASS' if len(rows)==2 and not rows[-1]['rc'] else 'FAIL'),indent=2))
