from pathlib import Path
import subprocess,json,shutil,hashlib
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3386';B=R/'out/t2592-thor-01';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cache={}
for i in range(16):
 mode='on'if i%2 else 'off';D=O/('pair-'+str(i)+'-'+mode);D.mkdir(exist_ok=True);T=R/'out/t3359'/('pair-'+str(i%2)+'-'+mode);elf=(O if mode=='on'else B)/'thor.elf';h=sha(elf)
 for n in ['save-inventory.json','heap-test.json','task-test.json']:shutil.copyfile(T/n,D/n)
 shutil.copyfile((O if mode=='on'else B)/'thor-manifest.json',D/'thor-manifest.json')
 if mode not in cache:cache[mode]=subprocess.check_output(['wsl','-d','Ubuntu','--','aarch64-linux-gnu-nm',elf.as_posix().replace('V:','/mnt/v')],text=True)
 nm=cache[mode];syms={l.split()[-1]:int(l.split()[0],16)for l in nm.splitlines()if len(l.split())==3}
 names=['g_threads','vo_flips','native_enabled','lift_thread_switches']+(['draw_priority_enabled','lift_draw_priority_turns','lift_draw_priority_matches','lift_draw_priority_normal','draw_thread']if mode=='on'else [])
 (D/'symbols.json').write_text(json.dumps({k:syms[k]for k in names}))
 for n in ['run.py','launch.py','collect.py','measure.py','analyze.py']:
  s=(T/n).read_text().replace('t3359/pair-'+str(i%2)+'-'+mode,'t3386/pair-'+str(i)+'-'+mode)
  old=json.loads((T/'thor-manifest.json').read_text())['binary']['sha256'];s=s.replace(old,h)
  s=s.replace("env['ME1_NATIVE_THREADS']='1';env['ME1_COOP_SEMA_PARK']='"+str(i%2)+"';", "env['ME1_NATIVE_THREADS']='0';env['ME1_COOP_DRAW_PRIORITY']='"+str(i%2)+"';env['ME1_YIELD_QUOTA']='4096';")
  if n=='measure.py':
   s=s.replace("if k not in ['g_threads','vo_flips']", "if k not in ['g_threads','vo_flips','draw_thread']")
   a=s.index(" a=[(syms['vo_flips'],8)]");b=s.index(" m=memory(a);",a)
   s=s[:a]+" a=[(v,4 if k in ['native_enabled','draw_priority_enabled','lift_thread_switches']else 8)for k,v in syms.items()if k not in ['g_threads','draw_thread']]\n"+s[b:]
   a=s.index(' slots=[]');b=s.index(' extra=',a);s=s[:a]+" slots=[];descriptors={};draw_identity=[]\n if 'draw_thread'in syms:\n  tags=memory([(syms['draw_thread'],48)])[syms['draw_thread']]\n  for slot,marked in enumerate(tags):\n   if marked:\n    raw=memory([(syms['g_threads']+slot*263744+1472,64)])[syms['g_threads']+slot*263744+1472]\n    draw_identity.append(dict(slot=slot,guest_fn=hex(struct.unpack_from('<Q',raw)[0]),generation=struct.unpack_from('<Q',raw,48)[0],state=struct.unpack_from('<i',raw,56)[0]))\n"+s[b:]
   s=s.replace(" assert extra['coop_wait_enabled']==1 and extra['native_enabled']==1", " assert extra['draw_priority_enabled']==1 and extra['native_enabled']==0")
   s=s.replace(" rec=dict(variant=extra"," rec=dict(draw_identity=draw_identity,variant=extra")
   s=s.replace(" rec=dict(draw_identity=draw_identity,variant=extra", " assert extra['native_enabled']==0\n rec=dict(draw_identity=draw_identity,variant=extra")
  compile(s,str(D/n),'exec');(D/n).write_text(s)
print('Prepared 8 cooperative pairs, exact T2592 control, native=0 quota=4096 both')
