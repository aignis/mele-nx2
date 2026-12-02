from pathlib import Path
import json,hashlib
R=Path('V:/masseffect/me1-sw2');W=Path('V:/masseffect/wt-e1-native-compose')
for package in ['t1966-thor-console-load','t1966-thor-1g','t1966-thor-1g-continuation']:
 O=R/'out'/package;c=json.loads((O/'task-start.json').read_text())['known_difference']
 regions=[('image_args_main_stack_tls',0,0x03000000),('48_guest_thread_stacks',0x06000000,0x09000000),('libc_tables_scratch',0x0c000000,0x0d000000),('bare_reserved_heap_prefix',0x10000000,0x10001000),('heap',c['heap_start'],c['heap_end']),('direct',c['direct_start'],c['direct_end'])]
 for i,(name,start,end) in enumerate(regions):
  assert 0<=start<end<=c['arena']
  for n,s,e in regions[:i]:assert end<=s or start>=e,(name,n)
 allocations=[0xb800000,0x80000000,0x4000000,0x4000000,0x4000000,0x4000000];top=c['direct_start'];spans=[]
 for size in allocations:
  top=(top+0x1fffff)&~0x1fffff;assert size<=c['direct_end']-top;spans.append([hex(top),hex(top+size)]);top+=size
 result=dict(status='PASS_LAYOUT_BOUNDS',regions=[dict(name=n,start=hex(s),end=hex(e)) for n,s,e in regions],heap_capacity=c['heap_end']-c['heap_start'],direct_capacity=c['direct_end']-c['direct_start'],prior_observed_direct_allocations=spans,direct_tail_bytes=c['direct_end']-top,source_evidence=dict(threads='scripts/t1931/frozen/tmp/me1-build/t1931/providers/lift_threads.c: THREAD_MAX=48, stack_base=0x06000000, size=1MiB',libc='scripts/t1938/sw_libc_shims.c: LIBC_TABLES_OFF=0x0c000000; 16MiB reserved in this contract',image='guest_image 41426944 bytes below args at 0x02f00000'),limits=['Inherited GNM shim GNM_GUEST_SIZE=0x80000000; renderer not expanded or accredited','Inherited threads provider arena bounds remain 3.5GiB; its stack/TLS addresses remain below heap','No corpus regeneration or global provenance PASS','Contract uses observed allocation sequence, not a proof of all future direct requests'])
 (O/'layout-contract.json').write_text(json.dumps(result,indent=2)+'\n')
 print(package,result['heap_capacity'],result['direct_tail_bytes'])
