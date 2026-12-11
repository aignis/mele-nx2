from pathlib import Path
import sys,subprocess,json,hashlib,tarfile,io,shutil,struct,re
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2048-thor-f1';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t2048');B.mkdir(exist_ok=True,parents=True);S=B/'source';S.mkdir(exist_ok=True);C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts']))) as f:f.extractall(S,filter='data')
wrapper=S/'scripts/t1987/compile_with_receipt.py'
def compile(n,cmd,extra):
 obj=O/(n+'.o');dep=B/(n+'.d');cmd+=['-c','-o',str(obj),'-MMD','-MF',str(dep)];cmd[cmd.index('-c')+1:cmd.index('-c')+1]=[extra.pop(0)]
 wrapped=['python3',str(wrapper),'--object',str(obj),'--output-receipt',str(O/(n+'.receipt.json')),'--source-repo',str(R),'--source-commit',C,*extra,'--depfile',str(dep),'--depfile-repo-root',str(S),'--',*cmd]
 p=subprocess.run(wrapped,capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(n,p.stdout+p.stderr)
 rec=json.loads((O/(n+'.receipt.json')).read_text());assert sha(obj)==rec['object']['sha256']
 for x in rec['sources']+rec['headers']:
  if x.get('origin')!='generated':assert x['git_blob_sha256']==x['sha256_before']==x['sha256_after'],x
main=S/'scripts/t2039/main.c';incs=['-I'+str(S/'scripts/t2039'),'-I/home/icasula/e2-t1178-hle-thor/runtime/bare','-I/home/icasula/e2-t1178-hle-thor/runtime/switch/source','-I'+str(R/'out/codex-imports/final'),'-I'+str(R/'out/pd3-gen')]
compile('main',['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH','-DME1_HOST_REAL_OODLE',*incs],[str(main),'--source','scripts/t2039/main.c='+str(main)])
orig=Path('/tmp/me1-build/t1958/final-src/out/lift-gen/dispatch_gen.c');patched=B/'dispatch_gen.c';spec={'name':'T2048-T1999-dispatch-counter','script':{'git_path':'scripts/patch_dispatch_counter.py','local_path':str(S/'scripts/patch_dispatch_counter.py')},'inputs':[{'local_path':str(orig)},{'git_path':'scripts/t1999/transform.py','local_path':str(S/'scripts/t1999/transform.py')}],'outputs':[str(patched)],'command':['python3',str(S/'scripts/t1999/transform.py'),str(S/'scripts/patch_dispatch_counter.py'),str(orig),str(patched)]};sp=B/'transform.json';sp.write_text(json.dumps(spec))
compile('dispatch_gen',['aarch64-linux-gnu-gcc','-g','-O2','-fPIE'],[str(patched),'--generated-source',str(patched),'--transform-spec',str(sp)])
a=orig.read_text();b=patched.read_text()
def table(x):
 start=x.index('dispatch_row recomp_dispatch_rows[]');end=x.index('};',start)+2;return x[start:end]
entries=lambda x:re.findall(r'_fn_0x[0-9a-fA-F]+',table(x));assert table(a)==table(b) and len(entries(a))>75000
(O/'dispatch-table.json').write_text(json.dumps(dict(entries=len(entries(a)),unchanged=True,source_sha256=sha(orig),patched_sha256=sha(patched)))+'\n')
support=S/'scripts/t2048/observer_support.c';compile('observer_support',['aarch64-linux-gnu-gcc','-g','-O2'],[str(support),'--source','scripts/t2048/observer_support.c='+str(support)])
terminal=S/'runtime/switch/source/lift_terminal_record.c';compile('terminal_record',['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-I'+str(S/'runtime/switch/source')],[str(terminal),'--source','runtime/switch/source/lift_terminal_record.c='+str(terminal)])
combined=O/'main-effective.o';rcmd=['aarch64-linux-gnu-gcc','-r',str(O/'main.o'),str(O/'observer_support.o'),str(O/'terminal_record.o'),'-o',str(combined)];p=subprocess.run(rcmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
(O/'main-composition.json').write_text(json.dumps(dict(command=rcmd,inputs={str(O/(n+'.o')):sha(O/(n+'.o')) for n in ['main','observer_support','terminal_record']},output=str(combined),sha256=sha(combined)),indent=2)+'\n')
m=json.loads((R/'out/t2000-thor-f1a/manifest.json').read_text());replacements={n+'.o':R/'out/t2030-fast-path/linux-objects'/(n+'.o') for n in ['lift_dispatch','lift_fast_libc','lift_heap_core','lift_sync','lift_equeue','lift_videoout','sw_trampoline']};replacements.update({n+'.o':R/'out/t2039-thor-f1'/(n+'.o') for n in ['lift_heap','sw_libc_shims','lift_threads']});replacements.update({n+'.o':O/(n+'.o') for n in ['main','dispatch_gen']})
replacements['main.o']=combined
assert sha(replacements['lift_threads.o'])=='a89edcb7577bb7741879fb51cf924e11f9864d1145db76f73c6ded48bc317388';assert sha(replacements['sw_trampoline.o'])=='a979fded41aba797c86e605e19c0628334d6416551e43236a7500b63c8d42641'
expected={x['path']:x['sha256'] for x in m['retained_inputs']};cmd=[];inputs=[];replaced=[]
for p in m['link_command']:
 q=p
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  if Path(p).name in replacements:q=str(replacements[Path(p).name]);replaced.append(dict(previous=p,selected=q,sha256=sha(q)))
  inputs.append(dict(path=q,sha256=sha(q)))
 cmd.append(q)
assert len(inputs)==513 and len(replaced)==12
exe=O/'lift-host-thor-f1-t2048';assert not exe.exists();cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
s=syms(exe);old=syms(R/'out/t2000-thor-f1a/lift-host-thor-f1a-t2000');b=exe.read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise AssertionError('unmapped')
for x in m['application_probes']+m['task_probes']:
 v=s[x['symbol']]+int(x['host_pc'],16)-old[x['symbol']];assert word(v)==int(x['original'],16);x['host_pc']=hex(v)
x=m['ret_probe'];v=s[x['success_symbol']]+0x11c;assert word(v)==int(x['original'],16);x['host_pc']=hex(v);x['success_host_pc']=hex(s[x['success_symbol']])
m.update(task='T2048',source_commit=C,binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=inputs,link_command=cmd,replacements=replaced)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary'])
