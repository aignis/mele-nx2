"""Restore exactly eleven accredited audio accesses; retain all other F4 bytes."""
from pathlib import Path
import hashlib,json,re,sys
ROOT=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2')
OUT=ROOT/'out/t2423-audio-order'
PCS=[0x5eb741,0x5eb7c7,0x5eb8f2,0x5eba9e,0x5ebb05,0x5ebb56,0x5eb948,0x5ebae6,0x5eb890,0x5eb8de,0x5ebb1a]
sha=lambda b:hashlib.sha256(b).hexdigest()
def block(s,pc):
 a=s.index('    // 0x%x:'%pc);b=s.find('    // 0x',a+8);return a,b,s[a:b]
def prepare():
 OUT.mkdir(parents=True,exist_ok=True)
 f3=ROOT/'out/t2328-af-variant/sources/code_124.s';f4=ROOT/'out/t2354-f41/sources/code_124.s'
 before=f4.read_bytes();text=before.decode();ref=f3.read_text();rows=[]
 for pc in PCS:
  a,b,old=block(text,pc);r=block(ref,pc)[2]
  op=re.search(r'^    (?:ldr|str)b? [wx]\d+, \[x28, x16\]\n',old,re.M).group()
  seq=(re.search(r'    add x7, x16, #(?:3|7)\n.*?L_tso_done_\d+:\n',r,re.S) or re.search(r'    add x7, x28, x16\n    (?:stlr|ldapr)b? [wx]\d+, \[x7\]\n',r)).group()
  assert old.replace(op,seq)==r,hex(pc)
  text=text[:a]+r+text[b:]
  width=1 if op.split()[0].endswith('b') else (8 if op.split()[1].startswith('x') else 4)
  rows.append(dict(pc=hex(pc),role='publish' if op.strip().startswith('str') else 'observe',width=width,offset=int(re.search(r'add x16, x16, #(\d+)',old)[1]),before=old,after=r,sequence=seq,ordinary=op,reference_sha256=sha(r.encode())))
 reverse=text
 for row in rows:
  a,b,current=block(reverse,int(row['pc'],16));assert current==row['after'];reverse=reverse[:a]+row['before']+reverse[b:]
 assert reverse.encode()==before
 p=OUT/'code_124.s';p.write_bytes(text.encode())
 receipt=dict(task='T2423',status='EXACT_F3_AUDIO_RESTORE',sites=rows,reference=dict(path=str(f3),sha256=sha(f3.read_bytes())),baseline=dict(path=str(f4),sha256=sha(before)),source=dict(path=str(p),sha256=sha(p.read_bytes())),scope='Exactly 11 full instruction blocks restored to F3. Reverse delta recovers original F4 bytes, preserving mutex/atomics and every other access. Measured candidate unchanged; no 4.2 acceptance.')
 (OUT/'delta.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS exact 11 F3 instruction blocks; reverse delta identity');return receipt
if __name__=='__main__':prepare()
