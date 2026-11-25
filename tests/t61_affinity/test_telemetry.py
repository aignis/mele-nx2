#!/usr/bin/env python3
from pathlib import Path
import argparse,json,subprocess,re,hashlib
r=Path(__file__).resolve().parents[2];p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);src=r/'runtime/switch/source';records=[]
for ordinal in [1,2]:
 exe=a.out/('roles-'+str(ordinal));cmd=['cc','-std=gnu11','-O1','-g','-pthread','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-fno-sanitize-recover=all','-fno-omit-frame-pointer','-no-pie','-DLIFT_2C0_TEST','-DLIFT_T61_SERVICE_CORE_ORDINAL='+str(ordinal),'-I'+str(r/'tests/e1_b5/affinity_mock'),'-I'+str(src),str(r/'tests/t61_affinity/telemetry.c'),str(src/'lift_2c0.c'),str(src/'lift_session.c'),str(src/'lift_profile_integration.c'),'-Wl,--wrap=abort','-o',str(exe)]
 q=subprocess.run(cmd,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(a.out/(exe.name+'-build.log')).write_text(q.stdout);assert q.returncode==0,q.stdout
 for mode in (['normal'] if ordinal==1 else ['normal','unavailable']):
  case=a.out/(exe.name+'-'+mode);case.mkdir();log=case/'t8-telemetry.log';q=subprocess.run([str(exe),str(log),mode],cwd=case,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(case/'run.log').write_text(q.stdout);assert q.returncode==0,q.stdout
  text=log.read_text();assert 'RUN_BEGIN build=0123456789abcdef0123456789abcdef run=00000000000011110000000000002222' in text and 'RUN_END' in text
  if mode=='normal':
   samples=[l for l in text.splitlines() if ' SAMPLER ' in l];assert len(samples)==3 and 'seq=1 ' in samples[0] and 'tick=1000 ' in samples[0] and 'seq=2 ' in samples[1] and 'tick=2000 ' in samples[1]
   for line in samples:
    fields=dict(re.findall(r'(\w+)=([^\s]+)',line))
    for role in ['guest','cp','pending_ops','audio']:
     expected=1 if role=='guest' else 1<<ordinal
     assert int(fields[role+'_process'],16)==0x3f and int(fields[role+'_chosen'],16)==expected and int(fields[role+'_after'],16)==expected
     assert int(fields[role+'_core'])==(0 if role=='guest' else ordinal) and fields[role+'_rc']=='0,0,0,0,0'
  else:
   assert 'FATAL_AFFINITY' in text and 'cp_chosen=0 ' in text and 'cp_after=3 ' in text and 'cp_core=0 ' in text and 'cp_rc=0,0,0,fffffffe,0' in text
   assert 'T61_PROFILE_UNAVAILABLE_PERSISTED' in q.stdout
  records.append({'ordinal':ordinal,'mode':mode,'status':'PASS','log':str(log),'sha256':hashlib.sha256(log.read_bytes()).hexdigest(),'scope':'Real 09b session/serializer + real binder with SVC model; not Horizon'})
(a.out/'result.json').write_text(json.dumps({'status':'PASS','samples_after_startup':True,'requested_applied_observed_cpu_persisted':True,'missing_third_core_marked_unavailable_before_abort':True,'records':records},indent=2)+'\n');print('T61_ROLE_TELEMETRY_PASS')
