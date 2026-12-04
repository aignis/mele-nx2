"""Correct only the regressed Thor libc; retain exact prior control inputs."""
from pathlib import Path
import subprocess,json,hashlib,struct
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3074';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
old=R/'out/t2737/off';q=read(old/'receipt.json');selected=q['selected'];bad=str(R/'out/t2693-runtime/sw_libc_shims.o');good=str(R/'out/t2592-thor-01/sw_libc_shims.o')
t=read(R/'out/t2592-thor-01/recipe.json');assert sha(good)==t['selected_objects']['sw_libc_shims'];assert selected[str(R/'out/t2592-thor-01/sw_libm_shims.o')]==t['selected_objects']['sw_libm_shims']
for p,h in selected.items():assert sha(p)==h,p
commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','e2/t3074-thor-control'],text=True).strip()
for p in ['scripts/t2039/sw_libc_shims.c','runtime/bare/libm_shims.c','runtime/switch/source/lift_hle_route.h']:
 b=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',commit+':'+p]);assert b==(R/'out/t2592-thor-01/source'/p).read_bytes(),p
cmd=[good if x==bad else x.replace(str(old),str(O)) for x in q['command']]
with (O/'link.log').open('w') as f:subprocess.run(cmd,check=True,stdout=f,stderr=subprocess.STDOUT)
loads={x[5:].strip() for x in (O/'thor.map').read_text().splitlines() if x.startswith('LOAD ')}
assert good in loads and bad not in loads
newsel={good if p==bad else p:sha(good) if p==bad else h for p,h in selected.items()};assert set(newsel)<=loads
nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(O/'thor.elf')],text=True);(O/'native-symbols.txt').write_text(nm)
syms=lambda text:{x.split()[-1]:int(x.split()[0],16) for x in text.splitlines() if len(x.split())==3}
ns=syms(nm);prev=syms(subprocess.check_output(['aarch64-linux-gnu-nm',str(old/'thor.elf')],text=True))
def relocate(pc):
 v=int(pc,16);a,k=max((a,k) for k,a in prev.items() if a<=v and k in ns);return hex(ns[k]+v-a)
m=read(old/'thor-manifest.json')
for row in m['application_probes']+m['task_probes']:row['host_pc']=relocate(row['host_pc'])
for k in ['host_pc','success_host_pc']:m['ret_probe'][k]=relocate(m['ret_probe'][k])
b=(O/'thor.elf').read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
def word(v):
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',b,pos+v-va)[0]
 raise ValueError(v)
for row in m['application_probes']+m['task_probes']+[m['ret_probe']]:assert word(int(row['host_pc'],16))==int(row['original'],16)
m.update(task='T3074',binary=dict(path=str(O/'thor.elf'),sha256=sha(O/'thor.elf'),bytes=len(b)),link_command=cmd,retained_inputs=[dict(path=p,sha256=h) for p,h in newsel.items()])
for f,v in [('thor-manifest.json',m),('symbols.json',{k:ns[k] for k in ['g_threads','vo_flips']}),('identity.json',dict(task='T3074',base='F4-V1+T2592 corrected',source_commit=commit,binary=m['binary'],map_sha256=sha(O/'thor.map'),native_symbols_sha256=sha(O/'native-symbols.txt'),windows=3,seconds_per_window=60,antecedent='out/t3057',scope='Linux CPU bank, renderer absent; no Switch timings')),('link-receipt.json',dict(selected=newsel,command=cmd,replaced={bad:good},conserved=len(selected)-1,previous_elf_sha256=sha(old/'thor.elf'),probes_checked=15))]:
 (O/f).write_text(json.dumps(v,indent=2))
subprocess.run(['aarch64-linux-gnu-objdump','-dr',good],stdout=(O/'libc-linked-route.dis').open('w'),check=True)
print('LINK_PASS',sha(O/'thor.elf'),len(newsel),flush=True)
