from pathlib import Path
import sys,struct,json,hashlib,subprocess,re
W=Path(__file__).resolve().parents[2];sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2863';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
C=R/'out/t2850/switch/switch.elf';B=R/'out/t2643/switch.elf';assert sha(C)=='f0291cb740119839069c04bee242744bc01b6b8bbddc3bcfdf684172a91c9c13';assert sha(B)=='a7560d92cb6b665c592f2e8fb32ad5c32f91a46b4c6bff2f3d6ed299dd8ddd89'
names=['_Unwind_RaiseException_Phase2','_Unwind_ForcedUnwind_Phase2','__libgcc_arm_za_disable','__libgcc_arm_tpidr2_save']
def signed(x,n):return x-(1<<n) if x&(1<<(n-1)) else x

def inspect(p,label):
 b,ss,syms,ph=read(p)
 def at(a,n):
  s=next(s for s in ss.values() if s[1]!=8 and s[3]<=a and a+n<=s[3]+s[5]);return b[s[4]+a-s[3]:s[4]+a-s[3]+n]
 def word(a):return struct.unpack('<I',at(a,4))[0]
 dis=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d','--disassemble-symbols='+','.join(names),str(p)],text=True);(O/(label+'.asm')).write_text(dis)
 guard=syms['__aarch64_have_sme'][3];seg=next(x for x in ph if x[0]==1 and x[3]<=guard<x[3]+x[5]);assert at(guard,1)==b'\0' and seg[1]==4
 proofs=[];functions={}
 for name in names:
  a,z=syms[name][3:5];raw=at(a,z);ws=list(struct.unpack('<'+'I'*(z//4),raw));functions[name]=(a,ws)
  if name.startswith('__libgcc'):
   adrp,ldrb,cbz=ws[:3];assert adrp&0x9f00001f==0x9000000e and ldrb&0xffc003ff==0x394001ce and cbz&0xff00001f==0x3400000e
   loaded=(a&~4095)+(signed(((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2),21)<<12)+((ldrb>>10)&4095);assert loaded==guard
   ret=a+8+signed((cbz>>5)&0x7ffff,19)*4;assert word(ret)==0xd65f03c0
   proofs.append(dict(function=name,entry=hex(a),guard=hex(guard),readonly_zero=True,ret=hex(ret),proof='Entry ADRP/LDRB/CBZ reads immutable zero and branches directly to RET before TPIDR2 or SME'))
  else:
   hits=[i for i,w in enumerate(ws) if w==0xd53b2521];assert len(hits)==1;i=hits[0];j=i-7
   assert ws[j:j+3]==[0xd2800030,0xd503251f,ws[j+2]] and ws[j+2]&0xff00001f==0xb5000010
   target=a+(j+2)*4+signed((ws[j+2]>>5)&0x7ffff,19)*4
   assert a<=target<a+j*4
   proofs.append(dict(function=name,entry=hex(a),gcs_read=hex(a+i*4),chkfeat=hex(a+(j+1)*4),skip_target=hex(target),proof='MOV X16,1; CHKFEAT X16; CBNZ X16 skips GCSPR_EL0 on absence of GCS; inherited T1417 contract'))
  # Intraprocedural reachability from the ordinary function entry, enforcing the proven guard.
  forced=2 if name.startswith('__libgcc') else j+2
  seen=set();todo=[0]
  while todo:
   k=todo.pop()
   if k in seen or not 0<=k<len(ws):continue
   seen.add(k);w=ws[k]
   if w==0xd65f03c0:continue
   if w&0x7c000000==0x14000000:
    todo.append(k+1 if w&0x80000000 else k+signed(w&0x3ffffff,26));continue
   target=None
   if w&0xff000010==0x54000000 or w&0x7e000000==0x34000000:target=k+signed((w>>5)&0x7ffff,19)
   elif w&0x7e000000==0x36000000:target=k+signed((w>>5)&0x3fff,14)
   if target is not None:
    todo.append(target)
    if k!=forced:todo.append(k+1)
   else:todo.append(k+1)
  bad={k for k,w in enumerate(ws) if w in (0xd53b2521,0xd53bd0ae,0xd51bd0bf,0xd503447f,0xd503467f,0x04305a10,0x04e0e3f0) or w&0xfffffff0==0xe1206200}
  assert not bad&seen,(name,bad&seen)
  proofs[-1].update(reachable_instructions=len(seen),restricted_instructions=len(bad),restricted_unreachable_from_entry=True,assumption='Ordinary function entry; no arbitrary jumps into function interiors')
 return functions,proofs
base,bp=inspect(B,'base');candidate,cp=inspect(C,'candidate')
comparisons=[]
for name in names:
 a,old=base[name];b,new=candidate[name];assert len(old)==len(new);rel=[]
 for i,(x,y) in enumerate(zip(old,new)):
  if x==y:continue
  # Only PC-relative call/branch encoding and resolved immutable guard load may differ.
  if x&0x7c000000==0x14000000 and y&0xfc000000==x&0xfc000000:
   tx=a+4*i+signed(x&0x3ffffff,26)*4;ty=b+4*i+signed(y&0x3ffffff,26)*4
   def target_label(p,t):
    sy=read(p)[2];matches=[(n,t-v[3]) for n,v in sy.items() if v[3]<=t<v[3]+max(v[4],1)];return sorted(matches,key=lambda x:(x[1],x[0]))[0]
   assert target_label(B,tx)==target_label(C,ty)
  elif i==0 and name.startswith('__libgcc'):assert x&0x9f00001f==y&0x9f00001f==0x9000000e
  elif i==1 and name.startswith('__libgcc'):assert x&0xffc003ff==y&0xffc003ff==0x394001ce
  else:raise AssertionError((name,i,hex(x),hex(y)))
  rel.append(i*4)
 comparisons.append(dict(function=name,bytes=len(old)*4,nonrelocated_words_identical=True,relocated_offsets=rel))
prior=[R/'out/t1417-unwinder-nosve/receipt.json',W/'scripts/t2176/receipt.json',W/'scripts/t2176/scan.py']
r=dict(task='T2863',status='PASS_FOUR_INHERITED_GUARDS',elf=str(C),elf_sha256=sha(C),base_elf_sha256=sha(B),prior=[dict(path=str(p),sha256=sha(p))for p in prior],comparisons=comparisons,candidate_proofs=cp,base_proofs=bp,limits=['Only four inherited functions from T2857; no full rescan or candidate mutation.','CHKFEAT no-GCS behavior uses inherited T1417 architectural contract; SME proof uses immutable read-only zero as in T2176.','No QEMU, functional correctness or physical performance claim.'])
(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'])
