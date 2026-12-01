import struct,json,hashlib,collections
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2/out')
def elf(p):
 b=p.read_bytes(); off=struct.unpack_from('<Q',b,40)[0]; z,n=struct.unpack_from('<HH',b,58); ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)]; syms={}
 for s in ss:
  if s[1]!=2:continue
  t=ss[s[6]]; st=b[t[4]:t[4]+t[5]]
  for o in range(s[4],s[4]+s[5],s[9]):
   no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
   if no and idx:syms[st[no:st.index(0,no)].decode()]=(val,size)
 return b,ss,syms
def calls(b,ss,targets):
 result=collections.defaultdict(list)
 for s in ss:
  if s[1]==8 or not s[2]&4:continue
  for o in range(s[4],s[4]+s[5]-3,4):
   w=struct.unpack_from('<I',b,o)[0]
   if w&0x7c000000!=0x14000000:continue
   d=w&0x3ffffff;d=d-(1<<26) if d&(1<<25) else d
   pc=s[3]+o-s[4]; target=pc+d*4
   if target in targets:result[targets[target]].append(hex(pc))
 return dict(result)
base=R/'133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf'; b,ss,syms=elf(base)
names=['__wrap_nvIoctl','__wrap_nvIoctl2','__wrap_pthread_create']
targets={syms[n][0]:n for n in names}; bc=calls(b,ss,targets)
assert all(bc.get(n) for n in names),bc
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=R/folder
 oldcmd=json.loads((od/'rejected-t1733/link-inputs/link-command.json').read_text())['command']
 newcmd=json.loads((od/'link-inputs/link-command.json').read_text())['command']
 def wraps(cmd):return sorted(w.split('=')[1] for a in cmd for w in a.split(',') if w.startswith('--wrap='))
 assert sorted(wraps(oldcmd)+['nvIoctl','nvIoctl2','pthread_create'])==wraps(newcmd)
 vf=od/'verification.json'; v=json.loads(vf.read_text()); p=R.parent/v['artifacts']['elf_final']['path']; c,cs,ns=elf(p)
 changed=0
 for a,d in zip(ss,cs):
  if a[1]==8 or not a[2]&4:continue
  assert a[3:6]==d[3:6], 'Executable layout changed'
  for o in range(a[4],a[4]+a[5]-3,4):
   x=struct.unpack_from('<I',b,o)[0];y=struct.unpack_from('<I',c,o)[0]
   if x!=y:
    assert x in {0xd50339bf,0xd5033bbf,0xd5033abf} and y==0xd503201f,(hex(o),hex(x),hex(y))
    changed+=1
 assert changed==v['total_dmb_to_nop']
 assert {n:ns[n] for n in names}=={n:syms[n] for n in names}
 cc=calls(c,cs,targets); assert cc==bc
 proof={'status':'PASS','base_sha256':hashlib.sha256(b).hexdigest(),'elf_sha256':hashlib.sha256(c).hexdigest(),'executable_differences_only_DMB_to_NOP':changed,'wrapper_symbols':{n:ns[n] for n in names},'direct_branch_consumers_exactly_equal_133':cc,'coverage':'All executable section words compared; therefore all other wrapper code and call sites unchanged'}
 (od/'wrapper-consumers.json').write_text(json.dumps(proof,indent=2)); v['checks']['effective_wrapper_consumers']='PASS';v['checks']['executable_delta_only_declared_DMB_to_NOP']='PASS';v['wrapper_proof']='out/'+folder+'/wrapper-consumers.json';v['gates']={'review':'PENDING','isa':'PENDING','ftp':False}
 vf.write_text(json.dumps(v,indent=2));print(folder,'consumers/executable delta PASS',flush=True)
