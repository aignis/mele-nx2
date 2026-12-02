from pathlib import Path
import json,struct,hashlib,subprocess,datetime
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/I07-hit-prologue';E=O/'preconstructor-t1851';E.mkdir(exist_ok=True)
ns={};exec((R/'out/139-no-stack-dmb/startup-dossier-t1750.py').read_text().split("base=R/'133-savedata")[0],ns)
v=json.loads((O/'verification.json').read_text());elf=R/v['artifacts']['elf_final']['path'];b,s,y,ph=ns['read'](elf)
def dis(n,parent=False):
 if parent:
  pp=R/'out/night-20261201/I02-quota-native/I02-quota-native-ME1-nx2.elf';bb,ss,yy,pph=ns['read'](pp)
 else:pp=elf;yy=y
 a=yy[n][3];z=yy[n][4]
 if not z:z=next(t-a for t in sorted(set(q[3] for q in yy.values())) if t>a)
 out=E/(("I02-" if parent else '')+n+'.dis')
 subprocess.run(['llvm-objdump-19','-d','--start-address='+str(a),'--stop-address='+str(a+z),str(pp)],stdout=out.open('w'),check=True)
 print(n,hex(a),z,'parent',parent)
for n in ['memset','__nx_dynamic','____nx_dynamic_veneer','diagAbortWithResult','svcSetMemoryPermission','svcSetMemoryAttribute','recomp_lookup_guest','_recomp_guest_context_v2','__libnx_init_thread','__libc_init_array']:
 if n in y:dis(n)
for n in ['_recomp_indirect_call','_recomp_indirect_jump']:dis(n,True)
(E/'symbols.json').write_text(json.dumps({n:q for n,q in y.items() if n in ['recomp_dispatch_rows','recomp_dispatch_count','stop_pending','recomp_indirect_cache','recomp_indirect_packed_cache','_start'] or ('quota' in n and q[4]<100)},indent=2))
print('ELF SHA',hashlib.sha256(b).hexdigest())
