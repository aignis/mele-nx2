from pathlib import Path
import subprocess,json,hashlib,re
O=Path(__file__).resolve().parent;T=Path('/home/icasula/tools/herd79');L=T/'usr/share/herdtools7/herd'
cmd=[str(T/'libc/usr/lib64/ld-linux-x86-64.so.2'),'--library-path',str(T/'libc/usr/lib/x86_64-linux-gnu'),str(T/'usr/bin/herd7'),'-I',str(L),'-machsize','quad','-variant','mixed']
def arm(name,init,rows,cond):
 init=re.sub(r'(?<![A-Za-z0-9_])([0-9]+:X[0-9]+=)',r'uint64_t \1',init)
 initialized=set(re.findall(r'([0-9]+:X[0-9]+)=',init))
 observed=set(re.findall(r'([0-9]+:X[0-9]+)',cond))
 init+=''.join('uint64_t '+r+';' for r in sorted(observed-initialized))
 return 'AArch64 '+name+'\n{uint64_t x=0;uint64_t y=0;uint64_t data=0;uint64_t start=0;'+init+'}\n'+rows+'\nexists ('+cond+')\n'
cases={}
cases['control64']=(arm('control64','0:X1=x;0:X0=4294967297;','P0 ;\nSTR X0,[X1] ;\nLDR X2,[X1] ;','0:X2=4294967297'),'Always',[])
cases['atomic64']=(arm('atomic64','0:X1=x;0:X0=4294967297;1:X1=x;1:X0=8589934594;2:X1=x;','P0 | P1 | P2 ;\nSTR X0,[X1] | STR X0,[X1] | LDR X2,[X1] ;','2:X2=4294967298 \/ 2:X2=8589934593'),'Never',[])
cases['split_store']=(arm('split_store','0:X1=x;0:X3=y;1:X1=x;1:X3=y;2:X1=x;2:X3=y;','P0 | P1 | P2 ;\nMOV W0,#1 | MOV W0,#2 | LDR W2,[X1] ;\nSTR W0,[X1] | STR W0,[X1] | LDR W4,[X3] ;\nSTR W0,[X3] | STR W0,[X3] | NOP ;','2:X2=1 /\ 2:X4=2'),'Sometimes',[])
# Two complete stores, reader tears the conceptual pair into independent loads.
cases['split_read']=(arm('split_read','0:X1=x;0:X3=y;1:X1=x;1:X3=y;','P0 | P1 ;\nMOV W0,#1 | LDR W2,[X1] ;\nSTR W0,[X1] | LDR W4,[X3] ;\nSTR W0,[X3] | NOP ;','1:X2=1 /\ 1:X4=0'),'Sometimes',[])
cases['aba_reentry']=(arm('aba_reentry','0:X1=x;0:X0=4294967297;0:X3=8589934594;1:X1=x;','P0 | P1 ;\nSTR X0,[X1] | LDR X2,[X1] ;\nSTR X3,[X1] | LDR X4,[X1] ;\nSTR X0,[X1] | LDR X5,[X1] ;','1:X2=4294967298 \/ 1:X4=8589934593 \/ 1:X5=4294967298'),'Never',[])
for name,store,load,expected in [('prepublication','STLR','LDAR','Never'),('late_init_relaxed','STR','LDR','Sometimes')]:
 cases[name]=(arm(name,'0:X1=data;0:X2=start;1:X1=start;1:X2=data;','P0 | P1 ;\nMOV X0,#1 | '+load+' X0,[X1] ;\nSTR X0,[X1] | LDR X4,[X2] ;\n'+store+' X0,[X2] | NOP ;','1:X0=1 /\ 1:X4=0'),expected,[])
cases['c11_atomic64']=('C c11_atomic64\n{ int x=0; }\nP0(int *x) { atomic_store_explicit(x,17,memory_order_relaxed); }\nP1(int *x) { atomic_store_explicit(x,34,memory_order_relaxed); }\nP2(int *x) { int r0=atomic_load_explicit(x,memory_order_relaxed); }\nexists (2:r0=18 \/ 2:r0=33)\n','Never',['-model',str(L/'c11_orig.cat')])
# Isolate split access on the actual uint64_t object at offsets0/4.
cases['split_store64']=(arm('split_store64','0:X1=x;0:X3=x+4;1:X1=x;1:X3=x+4;2:X1=x;','P0 | P1 | P2 ;\nMOV W0,#1 | MOV W0,#2 | LDR X2,[X1] ;\nSTR W0,[X1] | STR W0,[X1] | NOP ;\nSTR W0,[X3] | STR W0,[X3] | NOP ;','2:X2=4294967298 \/ 2:X2=8589934593'),'Sometimes',['-variant','mixed'])
cases['split_read64']=(arm('split_read64','0:X1=x;0:X0=4294967297;1:X1=x;1:X0=8589934594;2:X1=x;2:X3=x+4;','P0 | P1 | P2 ;\nSTR X0,[X1] | STR X0,[X1] | LDR W2,[X1] ;\nNOP | NOP | LDR W4,[X3] ;','2:X2=1 /\ 2:X4=2'),'Sometimes',['-variant','mixed'])
cases['c11_atomic64']=('C c11_atomic64\n{ uint64_t x=0; }\nP0(uint64_t *x) { atomic_store_explicit(x,4294967297,memory_order_relaxed); }\nP1(uint64_t *x) { atomic_store_explicit(x,8589934594,memory_order_relaxed); }\nP2(uint64_t *x) { uint64_t r0=atomic_load_explicit(x,memory_order_relaxed); }\nexists (2:r0=4294967298 \/ 2:r0=8589934593)\n','Never',['-model',str(L/'c11_orig.cat')])
results=[]
for name,(text,expected,extra) in cases.items():
 p=O/(name+'.litmus');p.write_text(text);c=cmd[:-2]+extra+[str(p)];r=subprocess.run(c,capture_output=True,text=True);(O/(name+'.log')).write_text(r.stdout+r.stderr)
 passed=r.returncode==0 and any(line.startswith('Observation ') and (' '+expected+' ') in line for line in r.stdout.splitlines())
 results.append(dict(name=name,command=c,expected=expected,returncode=r.returncode,pass_or_mutant_rejected=passed,fixture_sha256=hashlib.sha256(p.read_bytes()).hexdigest()));print(name,r.returncode,passed, r.stderr[:180],flush=True)
(O/'model-results.json').write_text(json.dumps(dict(tool_version=subprocess.check_output(cmd+['-version'],text=True),results=results,all_pass=all(x['pass_or_mutant_rejected'] for x in results)),indent=2))
