"""Bounded offline T1178 classification and historical HLE boundary differential.
Run in Ubuntu: python3 scripts/t1753/diagnose.py --root /mnt/v/masseffect/me1-sw2
No game execution. Provider recorder verifies routing, NOT GNM effects.
"""
import argparse,hashlib,importlib.util,json,pathlib,subprocess,sys
P=pathlib.Path
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--root',type=P,required=True);ap.add_argument('--bank',action='store_true');ap.add_argument('--bank-only',action='store_true');a=ap.parse_args()
o=a.root/'out/night-20261201/hle-indexed';o.mkdir(parents=True,exist_ok=True)
if not a.bank_only:
 r=a.root/'out/t1178-hle-thor-series04';src=r/'sources'
 sys.path[:0]=[str(src),str(a.root/'tools')]
 import equivalence
 from submit_signature import decode
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 rows=[]
 for pair in json.loads((r/'audit.json').read_text())['work_pairs']:
  left,right=[r/pair[k]/'device' for k in ['left','right']]
  x,y=[equivalence.load(p) for p in [left,right]]
  report=dict(status='MISMATCH',checks=dict(ordered_events=x['events']==y['events'],per_submit=x['submits']==y['submits'],principal_checkpoints=x['logical_progress']==y['logical_progress']))
  assert not all(report['checks'].values())
  assert report['status']=='MISMATCH'
  first=next((i for i,(u,v) in enumerate(zip(x['events'],y['events'])) if u!=v),None)
  entry={k:pair[k] for k in ['phase','pair','left','right']};entry.update(checks=report['checks'],first_event_index=first,classification='different submitted PM4 inputs and principal checkpoints; HLE semantic attribution unproven')
  entry['event_shape_equal']=[(e['kind'],e.get('result',e.get('submit',{}).get('result'))) for e in x['events']]==[(e['kind'],e.get('result',e.get('submit',{}).get('result'))) for e in y['events']]
  m,n=[json.loads((p/'capture.json').read_text()) for p in [left,right]]
  u,v=m['events'][first],n['events'][first];entry['first_submit']=[u['id'],v['id']];entry['name']=u['name'];entry['returns']=[u['result'],v['result']]
  diffs=[]
  for b,c in zip(u['buffers'],v['buffers']):
   p,q=(left/b['path']).read_bytes(),(right/c['path']).read_bytes()
   if p==q:continue
   pp,qq=decode(p),decode(q);idx=next((j for j,(s,t) in enumerate(zip(pp,qq)) if s!=t),min(len(pp),len(qq)))
   diffs.append(dict(lane=b['lane'],sizes=[len(p),len(q)],paths=[(left/b['path']).relative_to(a.root).as_posix(),(right/c['path']).relative_to(a.root).as_posix()],sha256=[sha(left/b['path']),sha(right/c['path'])],first_packet=idx,packets=[pp[idx],qq[idx]],work_equal=x['submits'][u['id']-1]['work']==y['submits'][v['id']-1]['work']))
  entry['buffers']=diffs;entry['capture_hle_arguments']=False;entry['capture_provider_prestate']=False
  entry['binary_sha256']=[json.loads((p.parent/'execution.json').read_text())['binary_sha256'] for p in [left,right]]
  if entry['phase']=='AA':assert len(set(entry['binary_sha256']))==1
  rows.append(entry)
  print(entry['phase'],entry['pair'],'first submit',entry['first_submit'],'sizes',[v['sizes'] for v in diffs],flush=True)
 d=dict(task='T1753',status='CLASSIFIED_NOT_HLE_EQUIVALENCE',recipe='out/night-20261201/cpu-active-recipe.json',pairs=rows,cause='Strict gate compares already different PM4 command inputs and asynchronous boundary PCs; all four same-binary AA controls also differ. This establishes traversal/input differences, not their upstream cause.',falsifier='Identical complete HLE arguments and provider prestate producing different handler/lock/can_block/return/effects would refute a routing-only explanation. Those inputs were not captured in T1178.',proposed_delta_133='No runtime/index port authorized by this evidence. First add a bounded paired contract or capture before provider entry with all arguments, pointed inputs, provider state and effects; preserve 133 locks and activation ABI.',semantic_mismatch='UNRESOLVED_UPSTREAM; no assertion of noise, equivalence, or gain',nro=False)
 build=json.loads((r/'build.json').read_text());providers=[]
 for v in build['variants'].values():
  providers.append([p for cmd in v['commands'] for p in cmd if p.endswith('/sw_gnm_driver.o')])
 assert providers[0]==providers[1]
 d['shared_provider_link_inputs']=providers
 d['input_receipts']={(r/p).relative_to(a.root).as_posix():sha(r/p) for p in ['receipt.json','audit.json','build.json','preregistration.json']}
 (o/'diagnosis.json').write_text(json.dumps(d,indent=2)+'\n')
 print('Classified',len(rows),'pairs; first AB submit',rows[4]['first_submit'],flush=True)
else:
 d=json.loads((o/'diagnosis.json').read_text());rows=d['pairs']
if not (a.bank or a.bank_only):sys.exit(0)
import fcntl
h=P('/home/icasula/e2-t1173-hle-indexed');tmp=P('/tmp/me1-build/t1753');tmp.mkdir(parents=True,exist_ok=True)
# Existing production TU and fixtures; only entry point and provider boundary recorder change.
runner=(h/'runtime/host/run_hle_indexed.py').read_text();fixture=(h/'runtime/host/test_hle_indexed.c').read_text()
fixture=fixture.replace('STUB(me1_gnm_dispatch)','')
start=fixture.index('int main(')
fixture=fixture[:start]+r'''
static uint64_t seen[19],seen_hash;static unsigned calls;
int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){
 assert(!strcmp(n,"sceGnmSubmitCommandBuffers"));memcpy(seen,a,sizeof seen);calls++;
 uint64_t addr;uint32_t size;memcpy(&addr,guest+a[4],8);memcpy(&size,guest+a[3],4);
 seen_hash=14695981039346656037ull;for(unsigned i=0;i<size;i++){seen_hash^=guest[addr+i];seen_hash*=1099511628211ull;}
 *r=0;return 1;
}
int main(int argc,char**argv){
 assert(argc==2);guest=calloc(1,0x100000);assert(guest);FILE*f=fopen(argv[1],"rb");assert(f);
 size_t n=fread(guest+0x10000,1,0x10000,f);assert(feof(f));fclose(f);
 uint64_t addr=0x10000;uint32_t size=n;memcpy(guest+0x1000,&addr,8);memcpy(guest+0x1100,&size,4);
 uint64_t args[19]={0};for(unsigned i=0;i<19;i++)args[i]=0x1234000000000000ull+i;
 args[5]=1;args[4]=0x1000;args[3]=0x1100;args[2]=0x1200;args[10]=0x1300;
 HleImportDescriptor desc;hle_import_resolve("sceGnmSubmitCommandBuffers",&desc);
 assert(desc.index==0 && !desc.lock && !desc.can_block);
 uint8_t before[0x20000];memcpy(before,guest,sizeof before);uint64_t saved[19];memcpy(saved,args,sizeof saved);
 LiftHleResult x={.value=9,.fp_set=8,.fp_bits=7},y=x;
 uint64_t u=hle_dispatch_frame(desc.name,args,&x),hash=seen_hash;assert(calls==1&&!memcmp(seen,args,sizeof seen));
 assert(!memcmp(before,guest,sizeof before)&&!memcmp(saved,args,sizeof saved));
 uint64_t v=hle_dispatch_indexed(&desc,args,&y);assert(calls==2 && u==v && !memcmp(&x,&y,sizeof x));
 assert(hash==seen_hash&&!memcmp(seen,args,sizeof seen)&&!memcmp(before,guest,sizeof before)&&!memcmp(saved,args,sizeof saved));
 guest[0x10000]^=1;hle_dispatch_indexed(&desc,args,&y);assert(seen_hash!=hash);
 printf("PASS boundary index=0 lock=NULL can_block=0 provider=recorder ret=%llu bytes=%zu hash=%016llx negative=detected\n",(unsigned long long)v,n,(unsigned long long)hash);return 0;
}
'''
(tmp/'fixture.c').write_text(fixture)
# Reuse existing runner's libc host transformations exactly; stop before its compile/run stage.
ns={'__file__':str(h/'runtime/host/run_hle_indexed.py')};head=runner[:runner.index("a=argparse.ArgumentParser()")]
exec(head,ns);ns.update(o=tmp,p=h)
segment=runner[runner.index('commands=[]'):runner.index("s=run(['python3'")]
exec(segment,ns)
files=['runtime/switch/source/lift_sync.c','runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_fast_libc.c','runtime/bare/libm_shims.c','runtime/bare/guest_context.c','runtime/bare/guest_context.S']
cmd=['aarch64-linux-gnu-gcc','-static','-O2','-g','-pthread','-ffunction-sections','-fdata-sections','-fshort-wchar','-DME1_HOST_BENCH','-DLIFT_VIDEOCORE']
cmd+=['-I'+str(h/p) for p in ['runtime/bare','runtime/switch/source','out/codex-imports/final','out/pd3-gen','out/lift-gen']]
cmd += [str(h/p) for p in files]+[str(tmp/'fixture.c'),str(tmp/'sw_libc_shims.c'),'-lm','-Wl,--gc-sections','-o',str(tmp/'boundary')]
identity=[]
for name in files+['runtime/bare/libc_shims.c','runtime/bare/hle_call.h','runtime/host/test_hle_indexed.c','runtime/host/host_libc_patch.sed']:
 raw=(h/name).read_bytes();blob=subprocess.check_output(['git','-C',str(h),'show','HEAD:'+name]);assert raw==blob,name
 identity.append(dict(path=name,sha256=hashlib.sha256(raw).hexdigest(),blob_equal=True))
with (o/'build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
results=[]
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 for row in [rows[0],rows[4]]:
  for p in row['buffers'][0]['paths']:
   run=subprocess.run(['qemu-aarch64-static',str(tmp/'boundary'),str(a.root/p)],capture_output=True,text=True,timeout=30);assert run.returncode==0,run.stdout+run.stderr
   results.append(dict(input=p,output=run.stdout,rc=run.returncode))
import shutil
for name in ['boundary','fixture.c','sw_libc_shims.c']:
 shutil.copyfile(tmp/name,o/name)
(o/'boundary-results.json').write_text(json.dumps(dict(command=cmd,source_commit=subprocess.check_output(['git','-C',str(h),'rev-parse','HEAD'],text=True).strip(),identity=identity,binary_sha256=sha(tmp/'boundary'),fixture_sha256=sha(tmp/'fixture.c'),libc_sha256=sha(tmp/'sw_libc_shims.c'),results=results,scope='Real historical HLE chain/index dispatch, recorder provider; reconstructed canonical args from snapshots. No original args, GNM side effects, resource bytes or upstream causality reproduced.'),indent=2)+'\n')
d['boundary_test']='PASS: 4 captured buffers, chain/index identical canonical args and provider recorder; negative mutation detected';d['boundary_receipt']='out/night-20261201/hle-indexed/boundary-results.json';d['status']='CONCRETE_ATTRIBUTION_DISCARD_NOT_CANDIDATE_APPROVAL'
(o/'diagnosis.json').write_text(json.dumps(d,indent=2)+'\n');print(d['boundary_test'])
