from pathlib import Path
import os,subprocess,json,hashlib,shutil,sys,importlib.util,struct
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';S=W/'scripts/t1984';O=R/'out'/os.environ.get('T1984_PACKAGE','t1984-witness-v2');T=Path('/tmp/me1-build/t1984');T.mkdir(parents=True,exist_ok=True)
O.mkdir(exist_ok=True)
C=subprocess.check_output(['git','-C',str(R),'rev-parse',sys.argv[1]],text=True).strip()
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
base=R/'out/t1966-thor-1g-continuation';m=json.loads((base/'manifest.json').read_text());old=json.loads((base/'main-receipt.json').read_text());cc=old['command'][:]
cc=[x.replace('/mnt/v/masseffect/wt-e1-native-compose/scripts/t1966',str(S)).replace('/tmp/me1-build/t1966',str(T)) for x in cc]
obj=T/'main.o';headers=[('scripts/t1984/'+n,str(S/n)) for n in ['witness.h','decode.h','state.h','lift_guest_arena.h']]
spec=importlib.util.spec_from_file_location('receipt',S/'compile_with_receipt.py');rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
rec,rc,out,err=rw.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'main-receipt.json'),command=cc,source_repo=str(R),source_commit=C,sources=[('scripts/t1984/main.c',str(S/'main.c'))],headers=headers,depfile=str(T/'main.d'),depfile_repo_root=str(W))
(O/'main-build.log').write_text(out+err);assert rc==0,err
for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
shutil.copyfile(obj,O/'main.o');cmd=m['link_command'][:];expected={x['path']:x['sha256'] for x in m['retained_inputs']+m['new_objects']};expected[m['savedata_archive']['path']]=m['savedata_archive']['sha256'];retained=[]
for i,p in enumerate(cmd):
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  if Path(p).name=='main.o':cmd[i]=str(O/'main.o')
  else:retained.append(dict(path=p,sha256=sha(p)))
binary=O/'lift-host-thor133-t1984';cmd[cmd.index('-o')+1]=str(binary);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
s=syms(binary);oldsyms=syms(base/'lift-host-thor133-t1966');b=binary.read_bytes();phoff=struct.unpack_from('<Q',b,32)[0];ents,n=struct.unpack_from('<HH',b,54)
def word(va):
 for i in range(n):
  typ,flags,off,vaddr,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,phoff+i*ents)
  if typ==1 and vaddr<=va<vaddr+fs:return struct.unpack_from('<I',b,off+va-vaddr)[0]
 raise AssertionError('unmapped')
for x in m['application_probes']+m['task_probes']:
 delta=int(x['host_pc'],16)-oldsyms[x['symbol']];v=s[x['symbol']]+delta;assert word(v)==int(x['original'],16);x['host_pc']=hex(v)
x=m['ret_probe'];v=s[x['success_symbol']]+0x11c;assert word(v)==int(x['original'],16);x['host_pc']=hex(v);x['success_host_pc']=hex(s[x['success_symbol']])
m.update(task='T1984',source_commit=C,binary=dict(path=str(binary),sha256=sha(binary),bytes=binary.stat().st_size),retained_inputs=retained,new_objects=[dict(path=str(O/'main.o'),sha256=sha(O/'main.o'),receipt='main-receipt.json')],link_command=cmd,baseline_manifest_sha256=sha(base/'manifest.json'),scope='Read-only restoration witness, console saves and CROSS only; 1GiB heap retained, no Switch changes or profiling')
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary'])
