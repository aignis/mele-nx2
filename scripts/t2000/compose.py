from pathlib import Path
import subprocess,json,hashlib,shutil,struct,importlib.util
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2000-thor-f1a';W=R/'out/wt-e2-fixed';C='57a7502b14a08b89e72b9be96d5c92e7d63283e5';B=Path('/tmp/me1-build/t2000');B.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
m=json.loads((R/'out/t1984-witness-v2/manifest.json').read_text());src=O/'dispatch_guest.S';src.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':runtime/bare/dispatch_guest.S']))
header=O/'guest_context_asm.h';header.write_bytes(subprocess.check_output(['git','-C',str(R),'show',C+':runtime/bare/guest_context_asm.h']))
spec=importlib.util.spec_from_file_location('receipt',O/'compile_with_receipt.py');rw=importlib.util.module_from_spec(spec);spec.loader.exec_module(rw)
obj=B/'dispatch_guest.o';cc=['aarch64-linux-gnu-gcc','-g','-DLIFT_INDIRECT_CACHE','-I'+str(O),'-c',str(src),'-o',str(obj),'-MMD','-MF',str(B/'dispatch.d')]
rec,rc,out,err=rw.compile_with_receipt(object_path=str(obj),receipt_path=str(O/'dispatch-receipt.json'),command=cc,source_repo=str(R),source_commit=C,sources=[('runtime/bare/dispatch_guest.S',str(src))],headers=[('runtime/bare/guest_context_asm.h',str(header))],depfile=str(B/'dispatch.d'),depfile_repo_root=str(W));assert rc==0,err
for x in rec['sources']+rec['headers']:assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after']
shutil.copyfile(obj,O/'dispatch_guest.o');rows=json.loads((R/'out/t1967/receipt.json').read_text())['rows'];corpus={Path(x['object']).name:x for x in rows};cmd=[];inputs=[];replaced=[]
for p in m['link_command']:
 q=p
 if p.endswith(('.o','.a')):
  if Path(p).name in corpus:
   x=corpus[Path(p).name];q=x['object'];assert sha(q)==x['object_sha256']
  elif Path(p).name=='dispatch_guest.o':q=str(O/'dispatch_guest.o')
  inputs.append(dict(path=q,sha256=sha(q)))
  if p!=q:replaced.append(dict(previous=p,selected=q,sha256=sha(q)))
 cmd.append(q)
assert len(replaced)==467
exe=O/'lift-host-thor-f1a-t2000';assert not exe.exists();cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-2000:]
def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
s=syms(exe);old=syms(R/'out/t1984-witness-v2/lift-host-thor133-t1984');b=exe.read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise AssertionError('unmapped')
for x in m['application_probes']+m['task_probes']:
 v=s[x['symbol']]+int(x['host_pc'],16)-old[x['symbol']];assert word(v)==int(x['original'],16);x['host_pc']=hex(v)
x=m['ret_probe'];v=s[x['success_symbol']]+0x11c;assert word(v)==int(x['original'],16);x['host_pc']=hex(v);x['success_host_pc']=hex(s[x['success_symbol']])
m.update(task='T2000',source_commit=C,binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=inputs,link_command=cmd,replacements=replaced)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary'])
