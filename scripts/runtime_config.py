"""Linked configuration gate. ABI tags alone cannot establish runtime policy."""
from pathlib import Path
import hashlib,json,re,subprocess
OBJDUMP='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
PROFILE=Path(__file__).with_name('runtime_config70.json')
def disassemble(elf,name):
 text=subprocess.check_output([OBJDUMP,'-d','--disassemble='+name,str(elf)],text=True)
 rows=[]
 for line in text.splitlines():
  m=re.match(r'\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)',line)
  if m:rows.append((int(m[1],16),int(m[2],16),m[3]))
 if not rows:raise ValueError('CONFIG_MISSING_SYMBOL '+name+' (matching unstripped ELF required)')
 return rows

def hle_fingerprint(rows):
 # Conservative code-shape comparison, not a proof of semantic equivalence.
 # Remove link-layout immediates; preserve opcode/registers/control-flow length.
 words=[]
 for addr,w,asm in rows:
  if w&0x9f000000 in (0x10000000,0x90000000):w &= ~0x60ffffe0 # ADR/ADRP
  elif w&0xfc000000==0x94000000:w &= ~0x03ffffff # external BL address
  elif w&0x3b000000==0x39000000:w &= ~0x003ffc00 # unsigned load/store
  elif w&0x7f000000==0x11000000:w &= ~0x003ffc00 # ADD (address materialization)
  words.append(w.to_bytes(4,'little'))
 return hashlib.sha256(b''.join(words)).hexdigest()

def inspect(elf,authorization=None):
 profile=json.loads(PROFILE.read_text());errors=[];calls={}
 for name in ['me1_thread_metadata','me1_native_main_start']:
  rows=disassemble(elf,name)
  calls[name]=any(re.search(r'\bbl\b.*<svcSetThreadCoreMask(?:\+[^>]*)?>',asm) for _,_,asm in rows)
  if not calls[name]:errors.append('CONFIG_SIX_CORE '+name+': missing svcSetThreadCoreMask call; LIFT_T73_SIX_CORE runtime policy inconsistent with70 (ABI tag is insufficient)')
 fp=hle_fingerprint(disassemble(elf,'lift_patch_imports'))
 if fp!=profile['hle_fingerprint']:
  allow=json.loads(Path(authorization).read_text()) if authorization else {}
  if not (allow.get('reference_hle_fingerprint')==profile['hle_fingerprint'] and allow.get('candidate_hle_fingerprint')==fp and str(allow.get('authorization','')).strip()):
   errors.append('CONFIG_HLE lift_patch_imports: initialization differs from70; expected='+profile['hle_fingerprint']+' actual='+fp+'; explicit fingerprint-bound authorization required')
 return dict(status='FAIL' if errors else 'PASS',six_core_calls=calls,hle_fingerprint=fp,errors=errors,scope='linked six-core call sites and conservative HLE code-shape; not full runtime semantic equivalence')
