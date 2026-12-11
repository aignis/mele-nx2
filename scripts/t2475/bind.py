"""Offline ELF probe rebinding. Run only through prepare.py; no device calls."""
from pathlib import Path
import sys,json,subprocess,struct,copy,hashlib,functools
base,exe,manifest,identity,output=map(Path,sys.argv[1:])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def symbols(p):
 return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
@functools.lru_cache(maxsize=2)
def elf_bytes(p):return p.read_bytes()
def word(p,addr):
 b=elf_bytes(p);off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=addr<va+fs:return struct.unpack_from('<I',b,pos+addr-va)[0]
 raise ValueError('unmapped PC')
m=json.loads(manifest.read_text());ident=json.loads(identity.read_text());old={Path(x['path']).name:x['sha256'] for x in m['retained_inputs']};new={Path(p).name:h for p,h in ident['selected']['thor'].items()}
corpus=lambda n:n.startswith('code_') or n in ('guest_modules_synth.o','dispatch_gen.o','thor-dispatch_gen.o')
assert {n:h for n,h in old.items() if corpus(n)}=={n:h for n,h in new.items() if corpus(n)},'Runtime-only candidate required'
def thread_size(p):
 lines=subprocess.check_output(['aarch64-linux-gnu-nm','-S',str(p)],text=True).splitlines()
 return next(int(x.split()[1],16) for x in lines if x.split()[-1]=='g_threads')
assert thread_size(base)==thread_size(exe),'Thread registry ABI size changed; reader needs review'
a,b=symbols(base),symbols(exe);proof=[]
ret=dict(host_pc=m['ret_probe']['host_pc'],original=m['ret_probe']['original'])
for probe in m['application_probes']+m['task_probes']+[ret]:
 pc=int(probe['host_pc'],16);candidates=[(v,k) for k,v in a.items() if k.startswith(('_fn_','L_fn_')) and v<=pc];v,k=max(candidates)
 assert k in b;dest=b[k]+pc-v
 assert word(base,pc)==word(exe,dest)==int(probe['original'],16)
 proof.append(dict(symbol=k,offset=pc-v,old_pc=hex(pc),host_pc=hex(dest),original=probe['original']));probe['host_pc']=hex(dest)
m['ret_probe']['host_pc']=ret['host_pc'];m['ret_probe']['success_host_pc']=hex(b[m['ret_probe']['success_symbol']])
m['link_command']=ident['commands']['thor'];m['composition_identity_sha256']=sha(identity)
m.update(task='T2475',binary=dict(path=str(exe),sha256=sha(exe),bytes=exe.stat().st_size),retained_inputs=[dict(path=p,sha256=h) for p,h in ident['selected']['thor'].items()])
output.mkdir(exist_ok=True,parents=True)
for name,data in [('thor-manifest.json',m),('symbols.json',{k:b[k] for k in ['g_threads','vo_flips']}),('probe-proof.json',dict(method='unchanged corpus hash plus retained label offset and exact instruction word',probes=proof))]:
 (output/name).write_text(json.dumps(data,indent=2)+'\n')
