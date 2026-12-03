"""Restore only the fifteen reviewed worker accesses using exact existing F3 TSO lowering."""
from pathlib import Path
import hashlib,json,re,sys
ROOT=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2')
OUT=ROOT/'out/t2407-worker-order'
PCS=[0x163f036,0x163f04a,0x163f055,0x163f0c9,0x163f0da,0x163f0e5,0x163f1a6,0x163f1b2,0x163f38a,0x163f3b0,0x163f3bb,0x163f4c0,0x163f52b,0x163f553,0x163f570]
sha=lambda b:hashlib.sha256(b).hexdigest()
def block(s,pc):
 a=s.index('    // 0x%x:'%pc);b=s.find('    // 0x',a+8)
 return a,b,s[a:b]
def prepare():
 OUT.mkdir(parents=True,exist_ok=True)
 f3=ROOT/'out/t2328-af-variant/sources/code_369.s';f4=ROOT/'out/t2354-f41/sources/code_369.s'
 before=f4.read_bytes();text=before.decode();ref=f3.read_text();rows=[];image=(ROOT/'out/wt-yield/out/lift/guest_image.bin').read_bytes()
 for pc in PCS:
  a,b,old=block(text,pc);_,_,r=block(ref,pc)
  seq=re.search(r'    add x7, x16, #3\n.*?L_tso_done_\d+:\n',r,re.S).group()
  op=re.search(r'^    (?:ldr|str) w\d+, \[x28, x16\]\n',seq,re.M).group()
  assert old.count(op)==1
  new=old.replace(op,seq);assert new==r,hex(pc)
  # The complete instruction lowering, including flag helpers, equals F3 exactly.
  text=text[:a]+new+text[b:]
  offset=28 if '+0x1c]' in old.splitlines()[0] else 32
  size=7 if 'MOV' in old.splitlines()[0] and ', 0x1' in old.splitlines()[0] else (4 if 'CMP' in old.splitlines()[0] else 3)
  if '[R14+' in old.splitlines()[0]:size+=1
  rows.append(dict(pc=hex(pc),offset=offset,role='observe' if op.lstrip().startswith('ldr') else 'publish',guest_hex=image[pc:pc+size].hex(),before=old,after=new,sequence=seq,ordinary=op,reference_sha256=sha(r.encode())))
 reverse=text
 for row in rows:
  a,b,current=block(reverse,int(row['pc'],16));assert current==row['after'];reverse=reverse[:a]+row['before']+reverse[b:]
 assert reverse.encode()==before
 p=OUT/'code_369.s';p.write_bytes(text.encode())
 receipt=dict(task='T2407',status='EXACT_F3_15_ACCESS_RESTORE',sites=rows,reference=dict(path=str(f3),sha256=sha(f3.read_bytes())),baseline=dict(path=str(f4),sha256=sha(before)),source=dict(path=str(p),sha256=sha(p.read_bytes())),scope='Only 15 worker accesses; exact F3 crossing guards, LDAPR/STLR and DMB fallback. No new locks. Other F4 bytes identical by reverse substitution. F4 measurement input untouched. Does not close 4.2.')
 (OUT/'delta.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS exact 15 F3 instruction blocks; reverse delta identity')
 return receipt
if __name__=='__main__':prepare()
