"""Clean link one replacement into corrected F4; relocate and verify Thor probes."""
from pathlib import Path
import subprocess,json,hashlib,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3512';old=R/'out/t3074';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
q=json.loads((old/'link-receipt.json').read_text());replaced=str(R/'out/t2592-thor-01/sw_libc_shims.o');obj=str(O/'sw_libc_shims.o')
for p,h in q['selected'].items():assert sha(p)==h,p
assert sha(obj)==json.loads((O/'build.json').read_text())['object_sha256']
cmd=[obj if x==replaced else x.replace(str(old),str(O)) for x in q['command']]
p=subprocess.run(cmd,capture_output=True);(O/'link.log').write_bytes(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
def syms(p):return {x.split()[-1]:int(x.split()[0],16) for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(x.split())==3}
ns=syms(O/'thor.elf');prev=syms(old/'thor.elf')
def relocate(pc):
 v=int(pc,16);a,k=max((a,k) for k,a in prev.items() if a<=v and k in ns);return hex(ns[k]+v-a)
m=json.loads((old/'thor-manifest.json').read_text())
for row in m['application_probes']+m['task_probes']:row['host_pc']=relocate(row['host_pc'])
for k in ['host_pc','success_host_pc']:m['ret_probe'][k]=relocate(m['ret_probe'][k])
b=(O/'thor.elf').read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise ValueError(v)
for row in m['application_probes']+m['task_probes']+[m['ret_probe']]:assert word(int(row['host_pc'],16))==int(row['original'],16)
newsel={obj if p==replaced else p:sha(obj) if p==replaced else h for p,h in q['selected'].items()};loads={x[5:].strip() for x in (O/'thor.map').read_text().splitlines() if x.startswith('LOAD ')};assert set(newsel)<=loads and replaced not in loads
m.update(task='T3512',binary=dict(path=str(O/'thor.elf'),sha256=sha(O/'thor.elf'),bytes=len(b)),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in newsel.items()])
for f,v in [('thor-manifest.json',m),('symbols.json',{k:ns[k] for k in ['g_threads','vo_flips']}),('link-receipt.json',dict(selected=newsel,command=cmd,replaced={replaced:obj},conserved=len(newsel)-1,base_sha256=sha(old/'thor.elf'),candidate_sha256=sha(O/'thor.elf'),probes_checked=15))]:(O/f).write_text(json.dumps(v,indent=2))
print('LINK_PASS',sha(O/'thor.elf'),len(newsel),flush=True)
