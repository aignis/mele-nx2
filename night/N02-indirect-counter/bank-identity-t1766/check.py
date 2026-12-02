from pathlib import Path
import hashlib,json,struct,subprocess,fcntl,resource,datetime,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/N02-indirect-counter';E=R/'out/night-20261201/indirect-counter';D=O/'bank-identity-t1766'
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class ELF:
 def __init__(self,p):
  self.b=p.read_bytes();b=self.b;off=struct.unpack_from('<Q',b,40)[0];z,n,si=struct.unpack_from('<HHH',b,58);self.ss=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*z) for i in range(n)];st=self.ss[si];names=b[st[4]:st[4]+st[5]];self.sections={names[s[0]:names.index(0,s[0])].decode():s for s in self.ss};self.syms={};self.symtab=[]
  for s in self.ss:
   if s[1]!=2:continue
   t=self.ss[s[6]];text=b[t[4]:t[4]+t[5]]
   for off in range(s[4],s[4]+s[5],s[9]):
    no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,off);name=text[no:text.index(0,no)].decode();a=(name,idx,val,size);self.symtab.append(a)
    if name:self.syms[name]=a
 def data(self,name):
  _,idx,val,size=self.syms[name];s=self.ss[idx];off=s[4]+val-(s[3] if struct.unpack_from('<H',self.b,16)[0]!=1 else 0);return self.b[off:off+size]
 def provider(self,obj,name):
  _,idx,value,size=obj.syms[name];expected=bytearray(obj.data(name));dest=self.syms[name][2];relocs=0
  for rs in obj.ss:
   if rs[1]!=4 or rs[7]!=idx:continue
   for off in range(rs[4],rs[4]+rs[5],rs[9]):
    loc,info,add=struct.unpack_from('<QQq',obj.b,off)
    if not value<=loc<value+size:continue
    sym=obj.symtab[info>>32];typ=info&0xffffffff;pos=loc-value
    if sym[0] in self.syms:target=self.syms[sym[0]][2]+add
    elif obj.ss[sym[1]][1]==8:
     anchor=obj.syms['recomp_sample_enabled'];assert anchor[1]==sym[1];target=self.syms['recomp_sample_enabled'][2]-anchor[2]+sym[2]+add
    else:raise AssertionError(('unresolved',sym,typ))
    pc=dest+pos
    if typ==257:struct.pack_into('<Q',expected,pos,target)
    else:
     w=struct.unpack_from('<I',expected,pos)[0]
     if typ==275:
      delta=(target>>12)-(pc>>12);w=(w&~0x60ffffe0)|((delta&3)<<29)|(((delta>>2)&0x7ffff)<<5)
     elif typ==277:w=(w&~0x003ffc00)|((target&4095)<<10)
     elif typ in (282,283):w=(w&0xfc000000)|(((target-pc)>>2)&0x03ffffff)
     else:raise AssertionError(('reloc type',typ))
     struct.pack_into('<I',expected,pos,w)
    relocs+=1
  actual=self.data(name);assert actual==expected,('provider mismatch',name,len(actual),len(expected))
  return {'symbol':name,'bytes':size,'resolved_relocations':relocs,'linked_sha256':hashlib.sha256(actual).hexdigest(),'status':'EXACT_AFTER_RELOCATION'}
recipe=json.loads((E/'compose-recipe.json').read_text());old=json.loads((E/'results.json').read_text());v=json.loads((O/'verification.json').read_text());assert v['artifacts']['nro']['sha256'].startswith('4f596831')
files=[E/n for n in ['counter-qemu','cache','routes','dispatch_gen.o','compose-recipe.json','results.json','compile-receipt.json','dispatch_gen_patched.c','routes-adapted.c','cache-adapted.c','bare_dispatch_guest.S','stubs.S','cache-fixture.S','routes-fixture.S']]+[O/'verification.json',R/v['artifacts']['nro']['path']]
before={str(p):sha(p) for p in files};obj=ELF(E/'dispatch_gen.o');comparisons=[];runs=[];provider=[]
for n in ['counter-qemu','cache','routes']:
 p=E/n;assert sha(p)==recipe['artifacts'][n]['sha256'];elf=ELF(p)
 comparisons.append({'name':n,'historical_sha256':old['hashes'][n],'published_sha256':sha(p),'historical_identity_equal':old['hashes'][n]==sha(p),'historical_binary_available':False,'explanation':'Historical hash unavailable in retained executable; metadata-only equivalence cannot be certified. Re-execute published payload.'})
 for name in ['recomp_lookup_guest','recomp_dispatch_rows']:
  provider.append({'binary':n,**elf.provider(obj,name)})
# Standard QEMU bank exclusion used by E1; refuse concurrent emulator even if lock was ignored.
with open('/home/icasula/qemu-bank.lock','a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 scan=subprocess.run(['pgrep','-x','qemu-aarch64-st'],capture_output=True,text=True)
 assert scan.returncode==1,('QEMU already running',scan.stdout)
 commands=[('counter-qemu',E/'counter-qemu',[]),('cache',E/'cache',[])]+[(f'routes-{mode}-{i}',E/'routes',['on'] if mode=='ON' else []) for i in range(5) for mode in ['OFF','ON']]
 for name,p,args in commands:
  cmd=['qemu-aarch64-static','-cpu','max',str(p),*args];start=time.monotonic();run=subprocess.run(cmd,capture_output=True,timeout=240);log=D/(name+'.log');log.write_bytes(run.stdout+run.stderr);runs.append({'name':name,'command':cmd,'binary_sha256':sha(p),'returncode':run.returncode,'seconds':time.monotonic()-start,'log':str(log),'log_sha256':sha(log)});assert run.returncode==0,(name,run.returncode)
after={str(p):sha(p) for p in files};assert before==after
result={'task':'T1766','status':'PASS_PUBLISHED_PAYLOAD_REEXECUTED','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'nro':v['artifacts']['nro'],'comparisons':comparisons,'provider_checks':provider,'input_hashes_before':before,'input_hashes_after':after,'all_inputs_unchanged':True,'runs':runs,'lock':'/home/icasula/qemu-bank.lock LOCK_EX|LOCK_NB; no concurrent QEMU at entry','scope':'Only three republished AArch64 banks affected by historical hash mismatch; lookup and complete dispatch row provider match selected N02 object after resolving every relocation. Published binaries executed directly. Original outputs/results preserved.','limits':['Historical executable identity cannot be reconstructed; no claim that differences were metadata only','ASan/UBSan and historical negative unchanged and not repeated','QEMU functional checks do not certify physical ARM weak ordering, HLE service effects, startup/stability or performance','NRO not executed by these host banks; its selected provider is hash-bound through verification.json and compile receipt']}
(O/'bank-identity.json').write_text(json.dumps(result,indent=2));print(result['status'],len(runs),'runs',len(provider),'provider checks')
