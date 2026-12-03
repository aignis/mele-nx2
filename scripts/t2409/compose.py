"""Compose isolated 3.2 against exact F3-AF, without executing Thor."""
from pathlib import Path
import subprocess,json,hashlib,shutil,shlex,os,struct,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2409-fp';F=R.parent/'build/t2409-fp';B=Path('/tmp/me1-build/t2409');C=R/'out/t2382-t2388-fp-candidate';A=R/'out/t2328-af-variant'
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,n):
 with (O/n).open('w') as f:subprocess.run(cmd,cwd=B,stdout=f,stderr=subprocess.STDOUT,check=True)
for p in [O,F,B]:p.mkdir(parents=True,exist_ok=True)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
cand=read(C/'delivery.json');th=read(R/'out/t2397-thor-fp/delivery.json');assert len(cand['objects'])==len(th['objects'])==466
for rows in [cand['objects'],th['objects']]:
 for r in rows:assert sha(r['path'])==r['sha256']
# Verify prior directed QEMU and incremental ISA evidence; final binding remains separate.
q=read(C/'bank/bank-result.json');fault=read(C/'bank/fault-result.json')
save('qemu-inherited.json',dict(bank=q,fault=fault,bank_sha256=sha(C/'bank/bank-result.json'),fault_sha256=sha(C/'bank/fault-result.json')))
base=R/'out/t2330-af';sm=read(base/'link-command.json');tm=read(A/'thor-manifest.json');artifacts={};links={}
for target,rows,m,command in [('linux',th['objects'],tm,tm['link_command']),('switch',cand['objects'],sm,sm['command'])]:
 old=tm['retained_inputs'] if target=='linux' else [dict(path=p,sha256=h) for p,h in read(base/'link-index.json')['inputs'].items()]
 for r in old:assert sha(r['path'])==r['sha256'],r['path']
 replacements={r['member']:r['path'] for r in rows};selected=set();cmd=[];inputs=[]
 rsp=O/(target+'-corpus.rsp');rsp.write_text('\n'.join(r['path'] for r in rows)+'\n')
 exe=F/(target+'.elf');mp=F/(target+'.map')
 for t in command:
  if t.startswith('@'):t='@'+str(rsp);selected.update(replacements)
  elif Path(t).name in replacements and t.endswith('.o'):selected.add(Path(t).name);t=replacements[Path(t).name]
  if t.startswith('-Wl,-Map='):t='-Wl,-Map='+str(mp)
  elif t.startswith('-Wl,-Map,'):t='-Wl,-Map,'+str(mp)
  cmd.append(t)
 cmd[cmd.index('-o')+1]=str(exe);assert len(selected)==466
 for t in cmd:
  if t.startswith('@'):inputs+=shlex.split(Path(t[1:]).read_text())
  elif t.endswith(('.o','.a')):inputs.append(t)
 before={p:sha(p) for p in inputs};os.environ.update(m.get('env',{}));run(cmd,target+'-link.log')
 assert all(sha(p)==h for p,h in before.items())
 loads=[x[5:].strip() for x in mp.read_text().splitlines() if x.startswith('LOAD ')]
 assert set(inputs)<=set(loads)
 preserved={r['path']:r['sha256'] for r in old if Path(r['path']).name not in replacements}
 assert all(before[p]==h for p,h in preserved.items())
 links[target]=dict(command=cmd,inputs=before,preserved=preserved,map_sha256=sha(mp),reference_manifest_sha256=sha(A/'thor-manifest.json' if target=='linux' else base/'link-command.json'))
 if target=='linux':
  syms={x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(exe)],text=True).splitlines() if len(x.split())==3}
  data=exe.read_bytes();off=struct.unpack_from('<Q',data,32)[0];ent,n=struct.unpack_from('<HH',data,54)
  def word(v):
   for i in range(n):
    typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*ent)
    if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',data,pos+v-va)[0]
   raise AssertionError('unmapped')
  sys.path.insert(0,str(W/'scripts/t2249'));from probes import resolve
  ret=dict(guest_pc=tm['ret_probe']['guest_ret'],original=tm['ret_probe']['original'])
  proof=resolve([C/'sources'/(Path(r['member']).stem+'.s') for r in rows],syms,word,tm['application_probes']+tm['task_probes']+[ret])
  tm['ret_probe']['host_pc']=ret['host_pc'];tm['ret_probe']['success_host_pc']=hex(syms[tm['ret_probe']['success_symbol']])
  tm.update(task='T2409',binary=dict(path=str(O/exe.name),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=[dict(path=p,sha256=h) for p,h in before.items()],link_command=cmd)
  save('probe-proof.json',proof);save('thor-manifest.json',tm)
 else:
  patched=F/'switch-nx2.elf';nro=F/'FP32-ME1.nro'
  run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(exe),str(patched)],'patch-libgcc.log')
  run(['/opt/devkitpro/tools/bin/elf2nro',str(patched),str(nro),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
  run(['python3',str(W/'scripts/check_nro.py'),str(nro),str(patched)],'check_nro.log')
  for p in [patched,nro]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(sha256=sha(p),bytes=p.stat().st_size)
 for p in [exe,mp]:shutil.copy2(p,O/p.name);artifacts[p.name]=dict(sha256=sha(p),bytes=p.stat().st_size)
 save('link-index.json',links)
save('verification.json',dict(task='T2409',status='READY_FOR_SINGLE_REVIEW_AND_FINAL_ISA',artifacts=artifacts,corpus=466,changed=93,preserved=373,check_nro='PASS_STRUCTURAL',Thor='NOT_RUN',FTP='NOT_USED',ISA_objects='T2399_PASS_FINAL_BINDING_PENDING',optimization_accepted=False))
print('PASS Linux and Switch composed, probes rebased, check_nro structural PASS')
