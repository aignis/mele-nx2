"""Parameterize pinned E4/T3041 auditor, with explicit final helper-entry census."""
from pathlib import Path
import subprocess,hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3047';O.mkdir(exist_ok=True)
raw=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show','d251c3b5:scripts/t3041/audit.py'],text=True);(O/'auditor-original.py').write_text(raw)
s=raw.replace("OUT=ROOT/'out/t3041'","OUT=ROOT/'out/t3047'").replace("D=ROOT/'out/t3021'","D=ROOT/'out/t3044'").replace('ef4795e938edb6a43bccadd17e4ecec69f6233ad7c7d6add9324abf2fe3e0000','e92cadd2689add198e43722d38f802210a0d186717ec03675d5ab685976fc30a').replace("task='T3041'","task='T3047'").replace('out/t3041/selected-inputs.json','out/t3047/selected-inputs.json')
needle="receipt=json.loads((D/'receipt.json').read_text())"
s=s.replace(needle,needle+"\nreceipt['selected']={p.replace('/home/icasula/me1-build/t3019/ru','/tmp/me1-build/t3044/ru'):h for p,h in json.loads((ROOT/'out/t3021/receipt.json').read_text())['selected'].items()}\nreceipt['selected'][str(D/'unwind-dw2.o')]=sha(D/'unwind-dw2.o')")
# While scanning all final instructions, record every direct control-flow target into the helper.
s=s.replace("words={};fn='';bad=[];guarded=[];unknown=[];mnemonics={}","words={};fn='';bad=[];guarded=[];unknown=[];mnemonics={};routes=[]\n  helper_addr,helper_size,_=self.sym['__libgcc_arm_tpidr2_save']")
# Insert using exact source line anchor rather than modifying ISA patterns.
anchor="   if re.search(r'\\b(?:smstop|smstart|addsvl|cntd)\\b|\\bstr\\s+za\\b',asm):"
insert="""   if op in ('b','bl','cbz','cbnz','tbz','tbnz') or op.startswith('b.'):
    match=re.search(r'(?:0x)?([0-9a-f]+)\\s*(?:<[^>]+>)?$',asm)
    if match:
     target=int(match[1],16)
     if helper_addr<=target<helper_addr+helper_size:routes.append(dict(source=hex(addr),function=fn,target=hex(target),asm=asm))
"""
assert anchor in s;s=s.replace(anchor,insert+anchor).replace('return dict(scanned_words=len(words),','return dict(helper_direct_routes=routes,scanned_words=len(words),')
(O/'auditor.py').write_text(s)
(O/'parameterization.json').write_text(json.dumps(dict(source_commit='d251c3b564850c14ed777cab0c638838c5e121c2',source_sha256=hashlib.sha256(raw.encode()).hexdigest(),adapted_sha256=hashlib.sha256(s.encode()).hexdigest(),changes=['Candidate/output/task/hash parameters','Selected-input census remapped to restored T3019 objects plus explicit unwinder','Record direct branches into remaining helper; original ISA patterns and checks unchanged']),indent=2)+'\n')
p=subprocess.run(['python3',str(O/'auditor.py')],capture_output=True,text=True);(O/'audit.log').write_text(p.stdout+p.stderr);print(p.stdout);print(p.stderr);raise SystemExit(p.returncode)
