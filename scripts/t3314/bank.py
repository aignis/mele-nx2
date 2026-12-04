"""Selected writer files -> phase/cut/clock readers -> verdict -> existing HUD rasterizer.
Phase ledger, SDK clock/CPU and CP hooks are explicit fixture inputs/doubles.
"""
import json,subprocess,hashlib,importlib.util,copy,struct,zlib
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3314';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3314');B.mkdir(exist_ok=True,parents=True);G=['git','--git-dir='+str(R/'.git')]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def write(p,d):Path(p).write_text(json.dumps(d,indent=2))
# Reuse compile-only section of selected-writer bank, not its unit case loop.
s=(W/'scripts/t3299/bank.py').read_text(encoding='utf-8-sig');s=s[:s.index("s=importlib.util.spec_from_file_location")]
s=s.replace("O=R/'out/t3299'","O=R/'out/t3314/producer'").replace("B=Path('/tmp/me1-build/t3299')","B=Path('/tmp/me1-build/t3314/writers')")
# Pinned fixture changes only injected SDK clock baseline; writers remain receipt-exact.
f=(W/'scripts/t3299/fixture.cpp').read_text(encoding='utf-8-sig').replace('wall=1000','wall=20000');(B/'fixture.cpp').write_text(f);s=s.replace("W/'scripts/t3299/fixture.cpp'",repr(str(B/'fixture.cpp')));s=s.replace("name,src in", "name,src in");exec(compile(s,'selected-writer-compile','exec'),dict(__file__=str(W/'scripts/t3299/bank.py')))
d=O/'producer';p=subprocess.run([str(B/'writers/bank'),'normal'],cwd=d,capture_output=True,text=True);assert p.returncode==0,p.stderr
raw=lambda p:[json.loads(l)for l in Path(p).read_text().splitlines()]
j=raw(d/'joint-main.jsonl');ident=j[0];root={k:ident[k]for k in ('build','run','marker')};cuts=[r for r in j if r['kind']=='cut'];fr=raw(d/'frame-cpu-waits.jsonl');fc=[r for r in fr if r['kind']=='cut']
write(d/'tail.json',dict(identity=ident,selected_tickets=[102,103,104],events=raw(d/'events.jsonl')))
(d/'session.log').write_text('RUN_BEGIN build='+root['build']+' run='+root['run']+'\n');(d/'overlay.log').write_text('OVERLAY MARK tramo=1 ts=1000\n')
h=bytearray(96);h[16:20]=b'NRO0';h[64:80]=bytes.fromhex(root['build']);(d/'synthetic-header.nro').write_bytes(h)
clock=dict(source='system_tick',frequency_hz=1000000000,origin='injected common SDK tick',origin_verified=True,origin_evidence='BANK ONLY injected clock shared by SDK endpoint doubles; no Horizon accreditation',offset_ticks=0)
def trace(phase,epoch,generation):return dict(schema='T3305-system-tick-v1',identity=dict(root,phase=phase,epoch=epoch,generation=generation),clock=clock,phase_bounds=[2000,9000]if phase=='OFF'else[20000,25000],closed=True,loss=0,intervals=[])
off=trace('OFF',1,2);jointclock=trace('joint',2,1)
def endpoint(identity,tick,cpu,handle):return dict(identity=identity,clock=clock,before_tick=tick,after_tick=tick,cpu_ticks=cpu,cpu_frequency_hz=1000000000,cpu_rc=0,thread=dict(handle=handle,tid=handle,generation=1))
for role,handle in [('main',7),('cp',8)]:off['intervals'].append(dict(id='off-'+role,role=role,identity=off['identity'],begin=endpoint(off['identity'],2100,10,handle),end=endpoint(off['identity'],8000,20 if role=='main' else 10,handle)))
for a,b in zip(fc,fc[1:]):
 for role,index in [('main',0),('cp',1)]:
  x,y=a['threads'][index],b['threads'][index];jointclock['intervals'].append(dict(id=role+str(a['cut']),role=role,identity=jointclock['identity'],begin_cut=a['cut'],end_cut=b['cut'],begin=endpoint(jointclock['identity'],x['wall_end'],x['ticks'],x['handle']),end=endpoint(jointclock['identity'],y['wall_end'],y['ticks'],y['handle'])))
write(d/'off-clock.json',off);write(d/'joint-clock.json',jointclock)
js=dict(nro=str(d/'synthetic-header.nro'),nro_sha256=sha(d/'synthetic-header.nro'),**root,capture=1000,generation=1,phase='joint',epoch=2,session_log=str(d/'session.log'),overlay_log=str(d/'overlay.log'),joint_trace=str(d/'joint-main.jsonl'),frame_trace=str(d/'frame-cpu-waits.jsonl'),event_trace=str(d/'tail.json'),cp_binding_role=2,common_clock_trace=str(d/'joint-clock.json'))
records=[dict(kind='begin',identity=root),dict(kind='mark',root=root,time_ns=1000,timestamp_ns=1000)]
for phase,epoch,gen,start,end in [('OFF',1,2,2000,9000),('joint',2,1,20000,30000)]:
 base=dict(root=root,phase=phase,epoch=epoch,generation=gen)
 def add(kind,t,**kw):records.append(dict(kind=kind,time_ns=t,**base,**kw))
 add('phase_begin',start);add('context',start,settings_requested=dict(mode='performance'),settings_applied=dict(mode='performance'),clocks_mhz=dict(cpu=998,gpu=1007,emc=3200))
 sourceclock=off if phase=='OFF'else jointclock
 for it in sourceclock['intervals']:
  if it['role']!='main':continue
  def ep(p):return dict(phase=phase,epoch=epoch,generation=gen,wall_ns=p['before_tick'],frequency=p['cpu_frequency_hz'],handle=p['thread']['handle'],rc=p['cpu_rc'],ticks=p['cpu_ticks'])
  add('cpu_interval',it['end']['after_tick'],begin=ep(it['begin']),end=ep(it['end']),clocks_mhz=dict(cpu=998,gpu=1007,emc=3200))
 paths={'common_clock_trace':str(d/('off-clock.json'if phase=='OFF'else'joint-clock.json'))}
 if phase=='joint':paths.update({k:js[k]for k in ('frame_trace','joint_trace','event_trace','session_log','overlay_log')})
 for name,path in paths.items():add('artifact',end-2,name=name,path=path,sha256=sha(path))
 add('drain',end-1,pending=0,open_streams=0,loss=0,io_errors=0);add('phase_close',end,status='closed')
records.extend([dict(kind='exit',root=root,time_ns=31000),dict(kind='global_close',root=root,time_ns=31001,status='closed',pending=0,open_streams=0,io_errors=0)])
for n,r in enumerate(records):r['sequence']=n
ledger=O/'ledger.jsonl';ledger.write_text(''.join(json.dumps(r)+'\n'for r in records));spec=dict(ledger=str(ledger),nro=js['nro'],nro_sha256=js['nro_sha256'],joint_spec=js,common_clock_traces=dict(OFF=str(d/'off-clock.json'),joint=str(d/'joint-clock.json')))
reader=mod('phase',W/'scripts/t3303/read.py');base_result=reader.read(spec);assert base_result['sequence_valid']and base_result['clock_coverage'],base_result;assert base_result['joint_report']['core_complete'] and base_result['joint_report']['clock_coverage'],base_result
cmd=['g++','-std=c++20','-I'+str(W/'renderer/base133/layers/01'),'-I/opt/devkitpro/portlibs/switch/include',str(W/'scripts/t3314/raster.cpp'),'-o',str(B/'raster')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'raster-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
verdict=mod('verdict',W/'scripts/t3314/verdict.py');results=[]
for case in ['partial','missing-clock','foreign-phase','missing-C3']:
 q=copy.deepcopy(spec);original=(d/'joint-clock.json').read_text();frame_original=(d/'frame-cpu-waits.jsonl').read_text()
 if case=='missing-clock':q.pop('common_clock_traces')
 if case=='foreign-phase':
  bad=load(d/'joint-clock.json');bad['identity']['epoch']=99;write(d/'joint-clock.json',bad)
 if case=='missing-C3':
  rows=[r for r in raw(d/'frame-cpu-waits.jsonl') if not(r['kind']=='cut'and r['cut']==3)];(d/'frame-cpu-waits.jsonl').write_text(''.join(json.dumps(r)+'\n'for r in rows))
 if case in ('foreign-phase','missing-C3'):
  # Record altered fixture originals honestly: rejection must come from the
  # semantic phase/cut join, rather than only an outdated artifact digest.
  caseledger=copy.deepcopy(records)
  for record in caseledger:
   if record['kind']=='artifact':record['sha256']=sha(record['path'])
  path=O/(case+'-ledger.jsonl');path.write_text(''.join(json.dumps(record)+'\n'for record in caseledger));q['ledger']=str(path)
 r=reader.read(q);write(O/(case+'-result.json'),r)
 state,text=verdict.format_verdict(r,cp_doubles=True)
 assert not r['complete'];(O/(case+'.txt')).write_text(text)
 if case=='partial':assert r['clock_coverage'] and r['joint_report']['core_complete']
 elif case=='missing-clock':assert not r['clock_coverage']
 else:assert not r['sequence_valid']or not r['clock_coverage']or not r['joint_report']['core_complete']
 p=subprocess.run([str(B/'raster'),str(O/(case+'.txt')),str(O/(case+'.ppm'))],capture_output=True,text=True);assert p.returncode==0,p.stderr
 rawppm=(O/(case+'.ppm')).read_bytes().split(b'\n',3)[3];scan=b''.join(b'\0'+rawppm[y*3840:(y+1)*3840]for y in range(720))
 def chunk(k,v):return struct.pack('>I',len(v))+k+v+struct.pack('>I',zlib.crc32(k+v)&0xffffffff)
 png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1280,720,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'');image=R/'out/png'/('t3314-'+case+'.png');image.write_bytes(png);results.append(dict(case=case,state=state,image=str(image),sha256=sha(image),sequence_valid=r['sequence_valid'],clock_coverage=r['clock_coverage'],complete=r['complete']))
 (d/'joint-clock.json').write_text(original);(d/'frame-cpu-waits.jsonl').write_text(frame_original)
write(O/'spec.json',spec);write(O/'bank.json',dict(status='PASS_PARTIAL_VERDICT_PATH',global_pass=False,cases=results,real='Receipt-selected joint/frame writers -> original files -> T3303/T3299/T3310 joins -> bank HUD callback -> existing T8::FpsHud rasterizer',doubles='Phase ledger/context/clock bounds and admission/RV_FRAME/SDK CPU endpoints injected; no final CP producer hooks. HUD callback is bank-only, not runtime wiring.',limits='No NRO, GPU, physical measures or exact simultaneous execution duration; scene/image gates remain incomplete.'))
print('PASS partial phase/cut/clock join -> verdict -> rasterized pending/error; CP and SDK doubles explicit')



