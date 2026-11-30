"""Frozen exact84 A/A then A/B protocol; no selective replacements."""
from pathlib import Path
import subprocess,json,hashlib,importlib.util,time,shutil,re,datetime,sys
R=Path(__file__).resolve().parents[3];T=Path(__file__).resolve().parent;O=R/'out/t1086/exact84';W=Path('/mnt/v/masseffect/me1-sw2/out/t1086/exact84')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def mod(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ana=mod('analysis',R/'tests/t976/analyze.py');base=Path('/home/icasula/e2-t1178-hle-thor');sys.path.insert(0,str(base/'tests/t1178'));fin=mod('finalize',base/'tests/t1178/finalize.py');eq=mod('equivalence',base/'tests/t1178/equivalence.py')
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
def call(c):return subprocess.check_output(adb+c,text=True).strip()
m=json.loads((O/'build.json').read_text());env=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1189/plan.json').read_text())['environment']
assert not call(['shell','ps -A | grep -E "lift-host|simpleperf|t1205-guest|t1198-guest" || true'])
for variant,p in [('control',Path(m['native_reference']['binary'])),('candidate',Path(m['variants']['candidate']['binary']))]:
 dest=W/('lift-host-1086exact84'+variant);shutil.copyfile(p,dest);remote='/data/local/tmp/me1-bank/'+dest.name
 call(['push','V:/masseffect/me1-sw2/out/t1086/exact84/'+dest.name,remote]);call(['shell','chmod 755 '+remote]);assert call(['shell','sha256sum '+remote]).split()[0]==sha(dest)
pins={str(p):sha(p) for p in [*sorted(T.glob('*.py')),O/'build.json',R/'tests/t976/protocol.json',*map(Path,m['unchanged_inputs'])]}
runs=[]
for prefix,count in [('aa',4),('pair',8)]:
 for i in range(count):
  for label in ('AB' if i%2==0 else 'BA'):runs.append(dict(name=prefix+str(i+1)+label,candidate=prefix=='pair' and label=='B'))
reg=dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=runs,environment=env,pins=pins,window=[30,150],clock='CLOCK_THREAD_CPUTIME_ID exact boundaries; independent whole-process CPU and wall',protocol_sha256=sha(R/'tests/t976/protocol.json'),AA_pairs=4,AB_pairs=8,order=['AB','BA'],cooldown_seconds=10,timeout_seconds=60,exclusions='retain all; no selective replacement; incomplete data never calibrated; functional failure rejects',classification='Native84 common85863e1b adapter; VC mock/paced silent audio; no performance or work equivalence claims from matched signatures',inputs='no external input; producer captures all observed input calls')
assert not (W/'preregistration.json').exists();save(W/'preregistration.json',reg)
def row(name):
 D=W/name/'device';result=json.loads((W/name/'result.json').read_text());text=(D/'startup.log').read_text();errors=[];out=dict(run=name,cpu_seconds=None,process_cpu_seconds=None,wall_seconds=None,functional=False)
 try:
  marks=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')]
  main=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
  assert [int(x['flip']) for x in marks]==[30,150];assert [int(x['flip']) for x in main]==[30,150]
  assert marks[0]['tid']==marks[1]['tid']==main[0]['tid']==main[1]['tid']==marks[0]['pid']==(D/'guest.pid').read_text().strip()
  assert marks[0]['lifetime']==marks[1]['lifetime'] and int(marks[0]['lifetime'])>0
  for f,x in zip([30,150],marks):
   stat=(D/f'boundary{f}.main.stat').read_text();fields=stat[stat.rindex(')')+2:].split();assert fields[19]==x['lifetime'] and stat.split()[0]==x['tid'];assert x['rusage_rc']=='0';assert int(x['before_ns'])<=int(x['wall_ns'])<=int(x['after_ns'])
  out.update(cpu_seconds=(int(marks[1]['cpu_ns'])-int(marks[0]['cpu_ns']))/1e9,process_cpu_seconds=(int(marks[1]['process_ns'])-int(marks[0]['process_ns']))/1e9,wall_seconds=(int(marks[1]['wall_ns'])-int(marks[0]['wall_ns']))/1e9,boundaries=marks,progress=main,blocks_delta=int(main[1]['blocks'])-int(main[0]['blocks']))
  out['functional']=result['sealed'] and not result['faults'] and result['complete'] and result['stop_reason']=='intentional_after_seal' and result['returncode']=='143'
  assert out['functional'],'functional gate failed'
  shutil.copyfile(D/'startup.log',D/'qemu.log');fin.finalize(D)
 except Exception as e:errors.append(str(e))
 out['errors']=errors;return out
rows=[];cal=None
for i,run in enumerate(runs):
 assert all(sha(p)==v for p,v in pins.items()),'frozen input changed'
 time.sleep(10)
 cmd=['python3',str(T/'run.py'),'--attempt',run['name'],'--seconds','60','--aa']+(['--candidate'] if run['candidate'] else [])
 with (W/(run['name']+'.log')).open('w') as f:rc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT).returncode
 assert rc==0,(run['name'],rc)
 rows.append(row(run['name']));save(W/'rows.json',rows);print(run['name'],rows[-1]['functional'],rows[-1]['cpu_seconds'],rows[-1]['errors'],flush=True)
 if i==7:
  cal=ana.ratio_summary(ana.ratios(rows,'cpu_seconds',['AB','BA']*2),4);cal['functional']=all(x['functional'] and not x['errors'] for x in rows);save(W/'calibration.json',cal)
  assert cal['status']=='COMPLETE' and cal['functional'],'AA incomplete; no candidate measurement'
  print('FROZEN_CALIBRATION',json.dumps(cal),flush=True)
assert all(sha(p)==v for p,v in pins.items())
summary=dict(calibration=cal,cpu=ana.ratio_summary(ana.ratios(rows[8:],'cpu_seconds',['AB','BA']*4),8),process_cpu=ana.ratio_summary(ana.ratios(rows[8:],'process_cpu_seconds',['AB','BA']*4),8),wall=ana.ratio_summary(ana.ratios(rows[8:],'wall_seconds',['AB','BA']*4),8),functional_passes=sum(x['functional'] for x in rows),identical_work_certified=False,Switch_validated=False)
statuses=[]
for i in range(8):
 report=eq.compare(W/('pair'+str(i+1)+'A')/'device',W/('pair'+str(i+1)+'B')/'device');save(W/('equivalence'+str(i+1)+'.json'),report);statuses.append(report['status'])
summary['strict_signatures']=statuses;v=summary['cpu'];g=cal['threshold'];summary['frozen_G']=g;summary['native_selected']=bool(summary['functional_passes']==24 and g<1 and v['CI95'][1]<=1-g and v['geometric_mean']<=1-g);save(W/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True)
