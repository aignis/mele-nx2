from pathlib import Path
import subprocess,json,hashlib,struct,shutil
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3386';B=Path('/tmp/me1-build/t3386');base=R/'out/t2592-thor-01';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((base/'thor-manifest.json').read_text());recipe=json.loads((base/'recipe.json').read_text());assert sha(base/'thor.elf')==m['binary']['sha256']
cmd=recipe['on']['link'];selected={x['path']:x['sha256']for x in m['retained_inputs']};replacements={}
for n in ['lift_threads','sw_libc_shims']:
 old=next(x for x in cmd if x.endswith('/'+n+'.o'));new=O/(n+'.o');shutil.copyfile(B/(n+'.o'),new);replacements[old]=str(new)
for x in cmd:
 if x.endswith(('.o','.a')):assert sha(x)==selected[x],x
cmd=[replacements.get(x,x)for x in cmd];cmd[cmd.index('-o')+1]=str(O/'thor.elf');cmd=[('-Wl,-Map,'+str(O/'thor.map'))if x.startswith('-Wl,-Map,')else x for x in cmd]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'link.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr[-3000:]
def symbols(p):return {x.split()[-1]:int(x.split()[0],16)for x in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines()if len(x.split())==3}
s=symbols(O/'thor.elf');old=symbols(base/'thor.elf')
def relocate(pc):
 value=int(pc,16);addr,key=max((v,k)for k,v in old.items()if v<=value and k in s);return hex(s[key]+value-addr)
for row in m['application_probes']+m['task_probes']:row['host_pc']=relocate(row['host_pc'])
for key in ['host_pc','success_host_pc']:m['ret_probe'][key]=relocate(m['ret_probe'][key])
binary=(O/'thor.elf').read_bytes();off=struct.unpack_from('<Q',binary,32)[0];entry,count=struct.unpack_from('<HH',binary,54)
def word(v):
 for i in range(count):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',binary,off+i*entry)
  if typ==1 and va<=v<va+fs:return struct.unpack_from('<I',binary,pos+v-va)[0]
 raise ValueError(v)
for row in m['application_probes']+m['task_probes']+[m['ret_probe']]:assert word(int(row['host_pc'],16))==int(row['original'],16)
m['binary']=dict(path=str(O/'thor.elf'),sha256=sha(O/'thor.elf'));m['link_command']=cmd
for row in m['retained_inputs']:
 if row['path'] in replacements:row.update(path=replacements[row['path']],sha256=sha(replacements[row['path']]))
(O/'thor-manifest.json').write_text(json.dumps(m,indent=2));(O/'symbols.json').write_text(json.dumps({k:s[k]for k in ['g_threads','vo_flips','lift_draw_priority_turns','lift_draw_priority_matches','lift_draw_priority_normal','lift_thread_switches']}))
(O/'composition.json').write_text(json.dumps(dict(base_elf=recipe['on_sha256'],elf=m['binary'],replacements=replacements,inputs=m['retained_inputs'],command=cmd,limits=['Inherited provenance gaps remain; no console claim','T2592 manifest link_command was stale; actual T2592 recipe on.link used and every selected input verified']),indent=2));print(m['binary'])
