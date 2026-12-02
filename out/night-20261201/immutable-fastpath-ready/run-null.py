import hashlib,json,subprocess,shutil,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201/immutable-fastpath';D=Path(__file__).resolve().parent;T=Path('/tmp/me1-build/t1803');T.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/'])>40*1024**3
sealed={str(p.relative_to(R)):sha(p) for p in O.iterdir() if p.is_file()}
asm=(O/'bare_dispatch_guest.S').read_text();macro=asm[asm.index('.macro IMMUTABLE_PROBE'):asm.index('.endm',asm.index('.macro IMMUTABLE_PROBE'))+5]
assert macro in (O/'resolver.S').read_text()
wrapper='\n.text\n.global probe_edge\nprobe_edge:\n stp x1,x2,[sp,#-32]!\n stp x3,x17,[sp,#16]\n IMMUTABLE_PROBE 1f,2f\n1: mov x0,#1\n b 3f\n2: mov x0,#0\n3: ldp x3,x17,[sp,#16]\n ldp x1,x2,[sp],#32\n ret\n'
(D/'probe-edge.S').write_text(macro+wrapper)
assert macro.count('    cbz x16,\\failure')==1
(D/'probe-edge-mutant.S').write_text(macro.replace('    cbz x16,\\failure','    nop // mutant: suppress null rejection')+wrapper)
idx=(((0x20^(0x20>>12))*0x9e3779b97f4a7c15)&((1<<64)-1))>>46
payload='#include <stdint.h>\ntypedef struct{uint64_t key;void(*fn)(void);} Row;\nconst Row recomp_dispatch_rows[]={{0x20,0}};\nconst uint32_t recomp_dispatch_index[262144]={['+str(idx)+']=1};\n'
(D/'probe-edge.c').write_text(payload+'#include <stdio.h>\nextern unsigned long probe_edge(uint64_t);\nint main(void){ if(probe_edge(0x20)!=0){puts("NULL_REJECTION_MUTANT_DETECTED");return 23;} if(probe_edge(0x21)!=0)return 24; puts("NULL_REJECTION_EDGE_PASS");return 0;}\n')
c=(O/'cache-adapted.c').read_text().split('int main(void)')[0];c=c.replace('extern int recomp_sample_enabled;','int recomp_sample_enabled;').replace('extern unsigned long recomp_lookup_calls;','unsigned long recomp_lookup_calls;')
c=c.replace('for(unsigned i=1;i<30;i++)if(i!=16)', 'for(unsigned i=8;i<30;i++)if(i!=16 && i!=17 && i!=18)')
c=c.replace('assert(captured.x[30]==expected_lr);', 'assert(captured.x[30]==expected_lr || ((uint32_t*)(uintptr_t)captured.x[30])[-1]==0xd63f0200u);')
c+='\n'+payload+'''
void *recomp_lookup_guest(uint64_t rip){assert(rip==0x20);recomp_lookup_calls++;return _fn_0x20;}
extern uint64_t recomp_indirect_cache[];
int main(void){
 for(unsigned mode=0;mode<2;mode++)for(unsigned state=0;state<3;state++){
  memset(recomp_indirect_cache,0,131072);
  uint64_t *e=recomp_indirect_cache+((0x20^(0x20>>12))&4095)*4;
  if(state==1)e[2]=1;
  if(state==2){e[0]=0x20;e[1]=0;e[2]=2;}
  lift_quota_left=100;unsigned long d=diag_calls,l=recomp_lookup_calls;
  if(mode)cache_jump(0x20);else cache_call(0x20);
  inspect(0x20);if(mode)assert(captured.x[30]==expected_lr);else assert(((uint32_t*)(uintptr_t)captured.x[30])[-1]==0xd63f0200u);assert(diag_calls==d+1 && recomp_lookup_calls==l+1 && lift_quota_left==99);
 }
 puts("NULL_FN_ORIGINAL_CALL_JMP_FALLBACK_ABI_PASS_6");return 0;
}
'''
(D/'null-fallback.c').write_text(c)
commands=[('build-edge',['aarch64-linux-gnu-gcc','-static','-O2',D/'probe-edge.c',D/'probe-edge.S','-o',T/'edge'],0),('edge',['qemu-aarch64-static','-cpu','max',T/'edge'],0),('build-mutant',['aarch64-linux-gnu-gcc','-static','-O2',D/'probe-edge.c',D/'probe-edge-mutant.S','-o',T/'mutant'],0),('mutant',['qemu-aarch64-static','-cpu','max',T/'mutant'],23),('build-fallback',['aarch64-linux-gnu-gcc','-static','-no-pie','-O2','-DLIFT_INDIRECT_CACHE','-I'+str(O),D/'null-fallback.c',R/'out/night-20261201/indirect-counter/cache-fixture.S',O/'bare_dispatch_guest.S','-o',T/'fallback'],0),('fallback',['qemu-aarch64-static','-cpu','max',T/'fallback'],0)]
results=[]
for name,cmd,expected in commands:
 cmd=list(map(str,cmd));t=time.monotonic();p=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(D/(name+'.log')).write_text(p.stdout+p.stderr);results.append(dict(name=name,command=cmd,returncode=p.returncode,expected=expected,duration_s=time.monotonic()-t));assert p.returncode==expected,(name,p.stderr[-2000:])
for p,h in sealed.items():assert sha(R/p)==h,p
reuse=[]
for name in ['results-initial.json','results-extended.json']:
 data=json.loads((O/name).read_text());assert all(t['returncode']==0 for t in data['tests']);reuse.append(dict(path=str((O/name).relative_to(R)),sha256=sha(O/name),tests=len(data['tests'])))
recipe=json.loads((O/'compose-recipe.json').read_text())
for obj in recipe['objects']:assert sha(R/obj['path'])==obj['sha256']
parent=R/'out/night-20261201/I01-dispatch-control/verification.json';pv=json.loads(parent.read_text())
recipe.update(task='T1803',status='READY_FOR_COMPOSITION_PARTIAL_DIAGNOSTIC',objects_ready=True,parent_recipe=str(parent.relative_to(R)),parent_nro=pv['artifacts']['nro'],pending=['Final link/check_nro; final independent startup/relocation/review and ISA gates'],reused_banks=reuse,quota_changed=False,compile='new null bank only',link=False,ftp=False)
(D/'compose-recipe.json').write_text(json.dumps(recipe,indent=2)+'\n')
report=dict(task='T1803',status='NULL_EDGE_AND_ORIGINAL_FALLBACK_PASS_MUTANT_KILLED',tests=results,sealed_inputs=sealed,reused_banks=reuse,inputs={str(p.relative_to(R)):sha(p) for p in [parent,R/'out/night-20261201/indirect-immutable-fastpath-recipe.json',R/'out/night-20261201/indirect-counter/cache-fixture.S']},new_sources={p.name:sha(p) for p in D.iterdir() if p.suffix in ['.py','.c','.S']},binaries={p.name:sha(p) for p in T.iterdir() if p.is_file()},free_bytes={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},limits=['Synthetic null row; real production objects unchanged','Prior component banks reused by hash, not rerun or independently reviewed','No final NRO link, correctness/performance or physical weak-order claim'])
(D/'verification.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'])
