from pathlib import Path
import subprocess,json,re,os
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1452';O.mkdir(parents=True,exist_ok=True)
U=(1<<64)-1
results=[]
def run(cmd,**kw):
 p=subprocess.run(cmd,capture_output=True,text=True,**kw)
 assert p.returncode==0,(cmd,p.stderr)
 return p
for platform,cc,cxx,prefix,extra in [('host','gcc','g++',[],[]),('qemu','aarch64-linux-gnu-gcc','/home/icasula/e3-t1259/tools/root/usr/bin/aarch64-linux-gnu-g++-13',['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu'],[]),('sanitized','gcc','g++',[],['-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie'])]:
 d=O/platform;d.mkdir(exist_ok=True)
 flags=['-O2','-g','-pthread','-D__SWITCH__','-I'+str(R/'tests/t1446/mock'),'-I'+str(R/'runtime/switch/source'),'-I'+str(T/'formatter'),*extra]
 for name,src in [('core',R/'runtime/switch/source/lift_terminal_record.c'),('sdk',T/'sdk.c')]:run([cc,*flags,'-std=gnu11','-c',str(src),'-o',str(d/(name+'.o'))])
 if platform=='qemu':
  run([cxx,'-B/usr/lib/gcc-cross/aarch64-linux-gnu/13/','-B/usr/aarch64-linux-gnu/bin/','-isystem','/usr/aarch64-linux-gnu/include',*flags,'-std=c++17','-c',str(T/'fixture.cpp'),'-o',str(d/'fixture.o')])
  run([cc,'-pthread',str(d/'fixture.o'),str(d/'core.o'),str(d/'sdk.o'),'/usr/aarch64-linux-gnu/lib/libstdc++.so.6','-o',str(d/'fixture')])
 else:run([cxx,*flags,'-std=c++17',str(T/'fixture.cpp'),str(d/'core.o'),str(d/'sdk.o'),'-o',str(d/'fixture')])
 for maximum in (0,1):
  for mode in (0,1,2,(1<<32)-1):
   log=d/f'{maximum}-{mode}.log'
   log.unlink(missing_ok=True)
   run([*prefix,str(d/'fixture'),str(log),str(maximum),str(mode)],timeout=30)
   rows=log.read_text().splitlines();row=next(x for x in rows if ' event=heartbeat ' in x)
   n=U if maximum else 0
   def scale(x):return x*3//4 if mode==1 else min(U,x+x//10) if mode==2 else x
   def thresholds(x):return '/'.join(str(min(max(0,x-k*1048576),scale(max(0,x-k*1048576)))) for k in (600,400,200))
   expected=dict(gpu_valid=str((1<<32)-1 if maximum else 0),scope='VMA_admission_including_inflight',**{k:str(n) for k in ['total','host_visible','total_limit','host_visible_limit','rejected','accounting_errors','driver_live','driver_peak','returned_to_driver','tracking_errors','reserve_failures','vma_failures','image_failures']},first_valid=str(maximum),first_result=str(-(1<<31) if maximum else 0),first_ns=str(n),first_origin='Z'*64 if maximum else 'unavailable',gc_mode=str(mode),gc_total=thresholds(n),gc_host=thresholds(n),gc_legacy='/'.join(str(scale(k*1048576)) for k in (1900,2050,2200)),truncated='0')
   gpu=row.split(' gpu=',1)[1];actual=dict(re.findall(r'(\w+)=([^ ]+)',gpu));assert actual==expected,(platform,maximum,mode,actual,expected)
   outer=row.split(' payload=',1)[0];assert outer.endswith(' truncated=0')
   payload=row.split(' payload=',1)[1];declared=int(re.search(r' payload_length=(\d+)',outer)[1]);assert len(payload)==declared
   fields=dict(re.findall(r'(\w+)=([^ ]+)',payload.split(' gpu=',1)[0]))
   assert fields=={'process_total_rc':str((1<<32)-1),'process_used_rc':str((1<<32)-1),'process_total_bytes':str(U),'process_used_bytes':str(U),'heap_region_address_rc':str((1<<32)-1),'heap_region_size_rc':str((1<<32)-1),'heap_region_address':'0xffffffffffffffff','heap_region_size_bytes':str(U),'process_available_interpretation':'not_free_memory','heap_region_size_interpretation':'virtual_region_not_allocator_free'},fields
   assert row.endswith(' truncated=0') and len(row)+1<4096 and len(payload)<=3072
   results.append(dict(platform=platform,maximum=maximum,mode=mode,gpu_bytes=len(gpu),payload_bytes=len(payload),record_bytes=len(row)+1,fields=len(actual),status='PASS'))
 print(platform,'8 complete-field cases PASS',flush=True)
(O/'result.json').write_text(json.dumps(dict(status='PASS',cases=results,formatter='Frozen real 124 TerminalGPU::Format; independent expected fields and thresholds; SDK mocked',max_gpu=max(x['gpu_bytes'] for x in results),max_payload=max(x['payload_bytes'] for x in results),max_record=max(x['record_bytes'] for x in results)),indent=2)+'\n')
