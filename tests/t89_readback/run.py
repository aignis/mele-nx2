from pathlib import Path
import subprocess,json,os,sys,hashlib
bank=Path(sys.argv[1]);labels=sys.argv[2:] or ['none','9,0,0,2','9,1,0,2','9,0,1,2','9,1,1,2','10,0,0,2','10,1,0,2','10,0,1,2','10,1,1,2']
rows=[]
for config in labels:
 slug=config.replace(',','-').replace(':','-');k=sum(1 for p in bank.glob('run-'+slug+'-*'));rd=bank/('run-'+slug+'-'+str(k));rd.mkdir();(rd/'user-data').mkdir()
 env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'))
 env.pop('T89_EXTRA',None);env.pop('T87_PATCH',None);env.pop('LD_PRELOAD',None)
 env.pop('T89_MEASURE',None);env.pop('T89_QUEUED',None)
 if config.startswith('q:'):env['T89_QUEUED']='1';effective=config[2:]

 elif config.startswith('m:'):env['T89_MEASURE']='1';effective=config[2:]
 else:effective=config
 if effective!='none':env['T89_EXTRA']=effective
 with (rd/'replay.log').open('w') as f:r=subprocess.run(['/usr/bin/xvfb-run','-a',str(bank/'replay'),'/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json','0x55c20000'],cwd=rd,env=env,stdout=f,stderr=f,timeout=240)

 row={'config':config,'directory':str(rd),'binary_sha256':hashlib.sha256((bank/'replay').read_bytes()).hexdigest(),'samples':{},'exit_code':r.returncode}
 for f in rd.glob('d10*.bin'):
  if 'image' not in f.name:continue
  b=f.read_bytes();assert len(b)==1440*816*2
  sample={}
  for group,x in [(303,536),(302,520)]:
   i=(56*1440+x)*2;sample[str(group)]={'U':b[i+1],'V':b[i]}
  row['samples'][f.name]={'sha256':hashlib.sha256(b).hexdigest(),'centers':sample}
 if r.returncode:
  rows.append(row);(rd/'numeric.json').write_text(json.dumps(row,indent=2));print(config,'FAILED',r.returncode,flush=True);continue
 row['final_RGBA_sha256']=hashlib.sha256((rd/'present-0.rgba').read_bytes()).hexdigest();row['final_PNG_sha256']=hashlib.sha256((rd/'present-0.png').read_bytes()).hexdigest()
 rows.append(row);(rd/'numeric.json').write_text(json.dumps(row,indent=2));print(config,row['final_RGBA_sha256'],{k:v['centers'] for k,v in row['samples'].items() if '59d81800' in k},flush=True)
(bank/'last-runs.json').write_text(json.dumps(rows,indent=2))
