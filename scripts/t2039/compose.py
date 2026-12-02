from pathlib import Path
import subprocess,json,hashlib,shutil,struct,tarfile,io
R=Path('/mnt/v/masseffect/me1-sw2');W=R/'out/wt-e2-fixed';O=R/'out/t2039-thor-f1';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t2039');B.mkdir(exist_ok=True,parents=True);S=B/'source';S.mkdir(exist_ok=True)
C='CURRENT_COMMIT';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free>40e9 and shutil.disk_usage('/mnt/v').free>40e9
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(['git','-C',str(R),'archive',C,'runtime','scripts/t2039','scripts/t1987']))) as f:f.extractall(S,filter='data')
incs=['-I'+str(p) for p in [S/'scripts/t2039',Path('/home/icasula/e2-t1178-hle-thor/runtime/switch/source'),S/'runtime/switch/source',S/'runtime/switch/savedata',S/'runtime/bare',R/'out/codex-imports/final',R/'out/pd3-gen',R/'out/lift-gen']]
for n in ['lift_heap','sw_libc_shims','lift_threads']:
 src=S/'scripts/t2039'/(n+'.c');obj=O/(n+'.o');dep=B/(n+'.d');cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-fshort-wchar','-DME1_HOST_BENCH',*incs,'-c',str(src),'-o',str(obj),'-MMD','-MF',str(dep)]
 wrapped=['python3',str(S/'scripts/t1987/compile_with_receipt.py'),'--object',str(obj),'--output-receipt',str(O/(n+'.receipt.json')),'--source-repo',str(R),'--source-commit',C,'--source',str(src.relative_to(S))+'='+str(src),'--depfile',str(dep),'--depfile-repo-root',str(S),'--',*cmd]
 p=subprocess.run(wrapped,capture_output=True,text=True);(O/(n+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr
m=json.loads((R/'out/t2000-thor-f1a/manifest.json').read_text());replacements={n+'.o':R/'out/t2030-fast-path/linux-objects'/(n+'.o') for n in ['lift_dispatch','lift_fast_libc','lift_heap_core','lift_sync','lift_equeue','lift_videoout','sw_trampoline']};replacements.update({n+'.o':O/(n+'.o') for n in ['lift_heap','sw_libc_shims','lift_threads']});expected={x['path']:x['sha256'] for x in m['retained_inputs']};cmd=[];inputs=[];replaced=[]
for p in m['link_command']:
 q=p
 if p.endswith(('.o','.a')):
  assert sha(p)==expected[p],p
  if Path(p).name in replacements:q=str(replacements[Path(p).name]);replaced.append(dict(previous=p,selected=q,sha256=sha(q)))
  inputs.append(dict(path=q,sha256=sha(q)))
 cmd.append(q)
assert len(replaced)==10
exe=O/'lift-host-thor-f1-t2039';assert not exe.exists();cmd[cmd.index('-o')+1]=str(exe);cmd=[('-Wl,-Map='+str(O/'link.map')) if x.startswith('-Wl,-Map=') else x for x in cmd]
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
m.update(task='T2039',source_commit=C,binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=inputs,link_command=cmd,replacements=replaced)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('LINKED',m['binary'])
