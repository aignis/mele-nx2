"""Prove selected unwinder, final CNTD ownership and source-to-bank relationship."""
from pathlib import Path
import sys,json,hashlib,struct,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3044';sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
elf=O/'masseffect-nx2.elf';b,ss,syms,ph=read(elf);hits=[]
for n,s in ss.items():
 if not s[2]&4:continue
 for i,(word,) in enumerate(struct.iter_unpack('<I',b[s[4]:s[4]+s[5]])):
  if word&0xffffffe0==0x04e0e3e0:
   addr=s[3]+i*4;owners=[name for name,x in syms.items()if x[3]<=addr<x[3]+x[4]];hits.append(dict(address=hex(addr),owners=owners))
assert len(hits)==1 and '__libgcc_arm_tpidr2_save' in hits[0]['owners'],hits
# Reprove the surviving helper is behind the read-only, zero SME feature flag.
def bytesat(addr,z):
 p=next(p for p in ph if p[0]==1 and p[3]<=addr and addr+z<=p[3]+p[5]);return b[p[2]+addr-p[3]:p[2]+addr-p[3]+z]
guard=syms['__aarch64_have_sme'][3];assert bytesat(guard,1)==b'\0';p=next(p for p in ph if p[0]==1 and p[3]<=guard<p[3]+p[6]);assert p[1]==4
addr=syms['__arm_tpidr2_save'][3];adrp,ldrb,cbz=struct.unpack('<III',bytesat(addr,12));assert adrp&0x9f00001f==0x9000000e and ldrb&0xffc003ff==0x394001ce and cbz&0xff00001f==0x3400000e
imm=((adrp>>29)&3)|(((adrp>>5)&0x7ffff)<<2);imm=imm-(1<<21)if imm&(1<<20)else imm;assert (addr&~4095)+(imm<<12)+((ldrb>>10)&4095)==guard
off=(cbz>>5)&0x7ffff;off=off-(1<<19)if off&(1<<18)else off;target=addr+8+off*4;assert bytesat(target,4)==struct.pack('<I',0xd65f03c0)
obj=O/'unwind-dw2.o';dis=subprocess.check_output(['/usr/bin/llvm-objdump-19','-d',str(obj)],text=True);(O/'unwinder.dis').write_text(dis);assert not re.search(r'\b(?:cntd|rdvl|addvl|addsvl|ptrue|smstart|smstop)\b|\bz[0-9]+\.[bhsdq]\b|\bp[0-9]+\.[bhsd]\b',dis)
m=(O/'masseffect.map').read_text();assert 'libgcc.a(unwind-dw2.o)'not in m
# Fresh exact-entry run; keep Horizon boundary separate from exception-bank success.
s=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','60f95c07:scripts/t3042/entry.py'],text=True).replace('out/t3042','out/t3044/entry').replace('out/t3021','out/t3044').replace('ef4795e938edb6a43bccadd17e4ecec69f6233ad7c7d6add9324abf2fe3e0000',sha(O/'masseffect-nx2.nro'))
(O/'entry-check.py').write_text(s);p=subprocess.run(['python3',str(O/'entry-check.py')],capture_output=True,text=True);(O/'entry-check.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
r=json.loads((O/'receipt.json').read_text());r['task']='T3044';r['candidate']='out/t3044/masseffect-nx2.nro';r['status']='LOCAL_GATES_PASS_INDEPENDENT_REVIEW_ISA_PENDING';r['cntd_check']=dict(unwinder_before=5,unwinder_after=0,all_final_CNTD=hits,surviving_helper_guard=dict(readonly_zero=True,address=hex(guard),branch_to_ret=hex(target)));r['qemu']=json.loads((O/'qemu.json').read_text());r['entry']=json.loads((O/'entry/entry.json').read_text());r['gates'].update(unwinder_SVE='ABSENT',exceptions='PASS_TWO_THREADS_TWO_DESTRUCTORS_CORTEX_A53',entry='EXECUTED_TO_FIRST_HORIZON_BOUNDARY',check_nro=0);(O/'receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status']);print(r['artifacts']['masseffect-nx2.nro'])
