"""Restore only the reviewed I/O completion reader using exact existing F3 TSO lowering."""
from pathlib import Path
import hashlib,json,re,sys
ROOT=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2')
OUT=ROOT/'out/t2416-io-counter-acquire'
PCS=[0x6da0f7,0x6da100,0x6da247,0x6da250,0x6da3f6,0x6da407,0x6da4e7,0x6da581,0x6da587,0x6daa97,0x6daaa0,0x6daba7,0x6dabb0]
sha=lambda b:hashlib.sha256(b).hexdigest()
def block(s,pc):
 a=s.index('    // 0x%x:'%pc);b=s.find('    // 0x',a+8)
 return a,b,s[a:b]
def prepare():
 OUT.mkdir(parents=True,exist_ok=True)
 f3=ROOT/'out/t2328-af-variant/sources/code_139.s';f4=ROOT/'out/t2354-f41/sources/code_139.s'
 before=f4.read_bytes();previous=ROOT/'out/t2412-io-acquire/code_139.s';previous_bytes=previous.read_bytes();text=previous_bytes.decode();ref=f3.read_text();rows=[];image=(ROOT/'out/wt-yield/out/lift/guest_image.bin').read_bytes()
 for pc in PCS:
  a,b,old=block(text,pc);_,_,r=block(ref,pc)
  seq=re.search(r'    add x7, x16, #3\n.*?L_tso_done_\d+:\n',r,re.S).group()
  op=re.search(r'^    (?:ldr|str) w\d+, \[x28, x16\]\n',seq,re.M).group()
  assert old.count(op)==1
  new=old.replace(op,seq);assert new==r,hex(pc)
  # The complete instruction lowering, including flag helpers, equals F3 exactly.
  text=text[:a]+new+text[b:]
  offset=208 if "+0xd0]" in old.splitlines()[0] else 212
  size=7 if "CMP" in old.splitlines()[0] else 6
  rows.append(dict(pc=hex(pc),offset=offset,role='observe' if op.lstrip().startswith('ldr') else 'publish',guest_hex=image[pc:pc+size].hex(),before=old,after=new,sequence=seq,ordinary=op,reference_sha256=sha(r.encode())))
 reverse=text
 for row in rows:
  a,b,current=block(reverse,int(row['pc'],16));assert current==row['after'];reverse=reverse[:a]+row['before']+reverse[b:]
 assert reverse.encode()==previous_bytes
 a,b,kept=block(text,0x6dc1e0);assert kept==block(ref,0x6dc1e0)[2]
 prior=__import__('json').loads((ROOT/'out/t2412-io-acquire/delta.json').read_text())['sites'][0];rows.append(prior)
 a,b,current=block(reverse,0x6dc1e0);assert current==prior['after'];reverse=reverse[:a]+prior['before']+reverse[b:]
 assert reverse.encode()==before
 p=OUT/'code_139.s';p.write_bytes(text.encode())
 receipt=dict(task='T2416',status='EXACT_F3_IO_ACQUIRE_RESTORE',sites=rows,previous=dict(path=str(previous),sha256=sha(previous_bytes)),reference=dict(path=str(f3),sha256=sha(f3.read_bytes())),baseline=dict(path=str(f4),sha256=sha(before)),source=dict(path=str(p),sha256=sha(p.read_bytes())),scope='13 external-counter readers plus retained completion reader 0x6dc1e0; observing zero does not establish subsequent releases finished; exact F3 crossing guards, LDAPR/STLR and DMB fallback. No new locks. Other F4 bytes identical by reverse substitution. F4 measurement input untouched. Does not close 4.2.')
 (OUT/'delta.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS exact 14 F3 instruction blocks; reverse delta identity')
 return receipt
if __name__=='__main__':prepare()
