#!/usr/bin/env python3
import subprocess,sys,re,json
from pathlib import Path
elf=Path(sys.argv[1]);out=Path(sys.argv[2])
# Filter in awk before Python to avoid decoding every instruction in the large corpus.
awk=r'''/^[0-9a-f]+ <.*>:/ {fn=$0} /tpidr_el0|axflag|xaflag|cntvct_el0|gcspr_el0|tpidr2_el0|smstop|addsvl|cntd|str[ \t]+za/ {print fn;print $0}'''
a=subprocess.Popen(['/usr/bin/llvm-objdump-19','-d',str(elf)],stdout=subprocess.PIPE)
b=subprocess.run(['awk',awk],stdin=a.stdout,capture_output=True,text=True);a.stdout.close()
assert a.wait()==0 and b.returncode==0
lines=b.stdout.splitlines();prohibited=[];observed=[]
for i in range(0,len(lines),2):
 f=re.match(r'^[0-9a-f]+ <(.*)>:',lines[i]).group(1);line=lines[i+1].strip();l=line.lower()
 if re.search(r'\bmrs\b.*\btpidr_el0\b|\b(?:axflag|xaflag)\b|\b(?:cntvct_el0|gcspr_el0|tpidr2_el0)\b',l):prohibited.append([f,line])
 if re.search(r'\b(?:smstop|addsvl|cntd)\b|\bstr\s+za\b',l):observed.append([f,line])
out.write_text(json.dumps(dict(elf=str(elf),prohibited=prohibited,observed_sme_sve=observed),indent=2))
print('ISA',len(prohibited),'prohibited;',len(observed),'observations');assert not prohibited
