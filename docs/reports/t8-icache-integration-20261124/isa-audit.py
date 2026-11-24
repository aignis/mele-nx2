import json,re,subprocess,sys
elf=sys.argv[1];out=sys.argv[2]
p=subprocess.Popen(['llvm-objdump-19','-d',elf],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1024*1024)
counts={k:0 for k in ['mrs_tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag','smstop']};sm=[];lines=0
for line in p.stdout:
 lines+=1; s=line.lower()
 if not any(k in s for k in ('tpidr_el0','tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag','smstop')): continue
 if re.search(r'\bmrs\s+[^,]+,\s*tpidr_el0\b',s):counts['mrs_tpidr_el0']+=1
 for k in ['tpidr2_el0','gcspr_el0','cntvct_el0','axflag','xaflag']:
  if re.search(r'\b'+k+r'\b',s):counts[k]+=1
 if re.search(r'\bsmstop\b',s):counts['smstop']+=1;sm.append(line.strip())
err=p.stderr.read();rc=p.wait();res={'tool':'llvm-objdump-19 -d','rc':rc,'lines':lines,'counts':counts,'smstop':sm,'stderr':err}
open(out,'w').write(json.dumps(res,indent=2)+'\n')
print(json.dumps(res));sys.exit(1 if rc or any(v for k,v in counts.items() if k!='smstop') else 0)
