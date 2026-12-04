"""Compile only isolated FP flag delta, preserve accepted runtime and rebind exact probes."""
from pathlib import Path
import json,hashlib,subprocess,sys,os,shutil,struct,concurrent.futures
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2737';B=Path('/tmp/me1-build/t2737');B.mkdir(parents=True,exist_ok=True)
os.environ.update(GIT_DIR=str(R/'.git/worktrees/wt-e1-plan-runtime'),GIT_COMMON_DIR=str(R/'.git'),GIT_WORK_TREE=str(W))
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
linux=lambda p:Path(p.replace('V:/','/mnt/v/').replace('V:\\','/mnt/v/').replace('\\','/'))
save=lambda p,v:Path(p).write_text(json.dumps(v,indent=2)+'\n')
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
port=read(O/'port.json');assert port['ported']==199 and not port['conflicts']
base=R/'out/t2438-f4-thor';identity=read(base/'identity.json');accepted=read(R/'out/t2693-final/accepted-base.json');assert accepted['source_object_link_verified']
# T3074: T2693 libc lost the two T2592 ID routes; select the certified T2592 object.
accepted['thor_replacements']['/mnt/v/masseffect/me1-sw2/out/t2039-thor-f1/sw_libc_shims.o']=str(R/'out/t2592-thor-01/sw_libc_shims.o')
assert sha(R/'out/t2592-thor-01/sw_libc_shims.o')=='730ee9ebafc1b8854a71e1a34bbf0bb341af63782e39457c43b8cfd78f1cecbf'
for old,new in accepted['thor_replacements'].items():
 identity['commands']['thor']=[new if x==old else x for x in identity['commands']['thor']];del identity['selected']['thor'][old];identity['selected']['thor'][new]=sha(new)
# Canonical exact selected source/object binding: no fallback to another corpus revision.
canonical={x['name']:x for x in read(R/'out/t2354-f41/thor-corpus-receipt.json')['rows']}
for recipe in ['t2390-ring-objects','t2414-f4-thor','t2425-f4-thor','t2438-f4-thor']:
 for x in read(R/('out/'+recipe+'/replacement-recipe.json'))['rows']:canonical[x['name']]=x
for row in port['rows']:
 c=canonical[row['member']];assert c['object_sha256']==row['object_sha256'],row['member']
 assert sha(linux(c['source']))==row['source_sha256'],('WRONG_SOURCE',row['member'])
 assert sha(linux(row['object']))==row['object_sha256']
for folder in ['compile-receipts','objects','off','on']:(O/folder).mkdir(exist_ok=True)
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
sys.path.insert(0,str(W/'scripts'));from cpu_abi import require
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=W,text=True).strip()
for rel in ['scripts/t2737/build.py','scripts/t2737/port.py']:
 blob=subprocess.check_output(['git','show',commit+':'+rel],cwd=W);assert (W/rel).read_bytes().replace(b'\r\n',b'\n')==blob

def compile(row):
 src=O/'sources'/(Path(row['member']).stem+'.s');obj=B/row['member'];rec=O/'compile-receipts'/(row['member']+'.json')
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-mcpu=cortex-a78c+crypto','-c',str(src),'-o',str(obj)]
 _,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(rec),command=cmd,generated_sources=[str(src)]);assert rc==0,err;require([obj]);dest=O/'objects'/obj.name;shutil.copyfile(obj,dest)
 return dict(old=str(linux(row['object'])),new=str(dest),source=str(src),source_sha256=sha(src),sha256=sha(dest),compile_receipt_sha256=sha(rec))
with concurrent.futures.ThreadPoolExecutor(4) as pool:changes=list(pool.map(compile,[r for r in port['rows'] if r['changed']]))
save(O/'changes.json',changes)
for mode in ['off','on']:
 d=O/mode;rep={r['old']:r['new'] for r in changes} if mode=='on' else {}
 selected={rep.get(p,p):sha(rep.get(p,p)) for p in identity['selected']['thor']}
 assert all(sha(p)==h for p,h in identity['selected']['thor'].items())
 cmd=[rep.get(x,x.replace(str(base),str(d))) for x in identity['commands']['thor']]
 with (d/'link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
 loads={x[5:].strip() for x in (d/'thor.map').read_text().splitlines() if x.startswith('LOAD ')};assert set(selected)<=loads
 assert not set(rep)&loads
 sources={k:linux(v['source']) for k,v in canonical.items()}
 if mode=='on':sources.update({Path(r['new']).name:Path(r['source']) for r in changes})
 syms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(d/'thor.elf')],text=True).splitlines() if len(x.split())==3}
 data=(d/'thor.elf').read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54)
 def word(v):
  for i in range(n):
   typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
   if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',data,pos+v-va)[0]
  raise AssertionError('unmapped')
 sys.path.insert(0,str(W/'scripts/t2249'));from probes import resolve
 m=read(base/'thor-manifest.json');ret=dict(guest_pc=m['ret_probe']['guest_ret'],original=m['ret_probe']['original'])
 proof=resolve(list(sources.values()),syms,word,m['application_probes']+m['task_probes']+[ret]);m['ret_probe']['host_pc']=ret['host_pc'];m['ret_probe']['success_host_pc']=hex(syms[m['ret_probe']['success_symbol']])
 m.update(task='T2737',binary=dict(path=str(d/'thor.elf'),sha256=sha(d/'thor.elf'),bytes=(d/'thor.elf').stat().st_size),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in selected.items()])
 save(d/'thor-manifest.json',m);save(d/'probe-proof.json',proof);save(d/'symbols.json',{k:syms[k] for k in ['g_threads','vo_flips']});save(d/'receipt.json',dict(mode=mode,selected=selected,changes=rep,command=cmd,sha256=sha(d/'thor.elf')))
print('PASS_COMPOSE_199_SITES_93_OBJECTS_ACCEPTED_RUNTIME')
