from pathlib import Path
import json,re,hashlib,math,statistics,importlib.util
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1087');T=W/'trial'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
reg=json.loads((T/'preregistration.json').read_text());rows=[]
for run in reg['runs']:
 d=T/run['name'];res=json.loads((d/'result.json').read_text());text=(d/'device/startup.log').read_text()
 marks=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')]
 progress=[dict(re.findall(r'(\w+)=([^\s]+)',l)) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
 assert [int(x['flip']) for x in marks]==[30,150] and [int(x['flip']) for x in progress]==[30,150]
 assert marks[0]['tid']==marks[1]['tid']==progress[0]['tid']==progress[1]['tid'] and marks[0]['lifetime']==marks[1]['lifetime']
 expected=json.loads((R/'out/trial/build.json').read_text())['binary_sha256'] if run['candidate'] else '0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29'
 assert json.loads((d/'execution.json').read_text())['binary_sha256']==expected
 assert json.loads((d/'environment.json').read_text())==reg['environment']
 assert 'T1087_SNAPSHOT' not in text and 'T1087_CAPTURE' not in reg['environment']
 functional=res['sealed'] and not res['faults'] and res['complete'] and res['stop_reason']=='intentional_after_seal' and res['returncode']=='143'
 row=dict(run=run['name'],functional=functional,blocks=int(progress[1]['blocks'])-int(progress[0]['blocks']))
 for key,field in [('cpu','cpu_ns'),('process','process_ns'),('wall','wall_ns')]:row[key]=(int(marks[1][field])-int(marks[0][field]))/1e9
 rows.append(row)
def summary(key):
 ratios=[]
 for i in range(1,9):
  a=next(x for x in rows if x['run']=='pair%02dA'%i);b=next(x for x in rows if x['run']=='pair%02dB'%i);ratios.append(b[key]/a[key])
 logs=[math.log(x) for x in ratios];mean=statistics.mean(logs);width=2.364624251*statistics.stdev(logs)/math.sqrt(8)
 return dict(ratios=ratios,geomean=math.exp(mean),ci95=[math.exp(mean-width),math.exp(mean+width)])
changed=[p for p,digest in reg['pins'].items() if sha(p)!=digest]
result=dict(task='T1087',runs=rows,functional_passes=sum(x['functional'] for x in rows),cpu=summary('cpu'),process=summary('process'),wall=summary('wall'),native_selected=False,script_pin_changes=changed,
 limitations='Some emitter/replay verification scripts evolved during the batch; their old pins and original preregistration are retained. Candidate binary, control binary, runner, environment, observer and selection remained frozen. This batch is diagnostic, not a fully compliant preregistered promotion experiment. No frame improvement or identical-work claim; no renderer on Thor.',
 decision='Do not promote on these main-thread CPU measurements. Retain the C++ core and Switch build as an isolated experiment; auxiliary-core replay gain is separate from whole-frame gain.')
(T/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:result[k] for k in ['functional_passes','cpu','process','wall','script_pin_changes','native_selected']},indent=2))
