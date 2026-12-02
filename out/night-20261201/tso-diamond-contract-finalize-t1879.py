from pathlib import Path
import subprocess,hashlib,json,gzip,struct,collections
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/night-20261201';D=O/'tso-diamond-contract';p=O/'tso-diamond-contract.json';j=json.loads(p.read_text());repo='/home/icasula/e1-spin-fastpath/src';cpu='dbf62b5c2a9492767030f44247607f5a8c5bcb3a';files=['runtime/bare/guest_call.S','runtime/bare/threads.S','runtime/switch/source/sw_trampoline.S','runtime/switch/source/lift_threads.c','runtime/switch/source/lift_guest_arena.c'];refs={}
for f in files:
 s=subprocess.check_output(['git','-C',repo,'show',cpu+':'+f]).decode();ll=s.splitlines();lines=[]
 terms=['x7','x16','x25','x28','nzcv'] if f.endswith('.S') else ['guest_context','aligned_alloc','align','mmap','ctx_switch','cpu','native_owner_yield']
 for i,l in enumerate(ll):
  if any(k in l for k in terms):lines.append(f'{i+1}: {l}')
 out=D/(Path(f).name+'.declared133-excerpts.txt');out.write_text('\n'.join(lines)+'\n');refs[f]={'reference_commit':cpu,'sha256':hashlib.sha256(s.encode()).hexdigest(),'excerpt':str(out.relative_to(R)),'limit':'Declared CPU reference, inherited source->object provenance incomplete; not proof of effective callback/scheduler equivalence.'}
j['condition_lifecycle']['declared133_runtime_references']=refs
# Independent whole-site raw-field validation of matched memory variants.
e=(R/'out/133-savedata-names-prepared/133-savedata-names-ME1-nx2.elf').read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',e);secs=[struct.unpack_from('<IIQQQQIIQQ',e,h[6]+i*h[11]) for i in range(h[12])];ns=secs[h[13]];names=e[ns[4]:ns[4]+ns[5]];text=next(s for s in secs if names[s[0]:names.index(0,s[0])]==b'.text');off=text[4]-text[3]
def w(a):return struct.unpack_from('<I',e,off+a)[0]
validated=0;ext=collections.Counter();nobjects=set()
with gzip.open(D/'sites.tsv.gz','rt') as f:
 next(f)
 for ln in f:
  a,obj,fn,kind,width,cond,match,reg=ln.split();a=int(a,16);width=int(width);reg=int(reg);load=kind=='load';mem=w(a-4 if load else a+4);fast=w(a+12 if load else a+16)
  assert (fast&31)==reg and (1<<((fast>>30)&3))==width
  assert w(int(cond,16))==0x36200087 and match=='1'
  if load:
   branch=w(a+4);ext['sign_extension_shape' if branch==0x14000004 else 'plain_shape']+=1
   if branch==0x14000004:
    z=w(a+16);assert z&31==reg and (z>>5)&31==reg
  validated+=1;nobjects.add(obj)
assert validated==1474760
j['independent_raw_validation']={'sites':validated,'corpus_objects':len(nobjects),'fast_slow_data_register_and_width_match':True,'exact_tbz_and_producers':True,'load_shapes':dict(ext),'sign_extension_limit':'Shape and matching source/destination fields validated; independent semantic decode of all signed forms remains a required gate.'}
j['control_work_options'].insert(0,{'option':'Fast fallthrough with original ordered and fenced paths','recommendation':'First control-only layout model; requires code generation/CFG review, not approved for implementation','change':'Invert TBZ to TBNZ to an outlined slow block; leave original ADD/EOR and fast LDAPR/STLR in fallthrough, slow block keeps original plain+DMB and returns to continuation.','benefit_scope':'Can avoid a taken fast-path branch while retaining the per-access predicate and every memory primitive; no assumption on runtime branch frequency. A simple inline swap may add an unconditional branch; outline/join placement must be proven.','preserve':'Every original crossing fallback, LDAPR/STLR width and sign extension, DMB option/placement, NZCV, scratch liveness, all-entry CFG and fault mapping.','tests':'Independent CFG/relocation/entry proof, forced fast+slow functional traces, signed-load and boundary models, callback/resume/fault controls; physical taken rates before cost claim.'})
j['recommendation']='Model control-only fast-fallthrough/outlined slowpath first, preserving both original memory paths. Always-fenced form is a separate equivalence/cost experiment, not presumed faster. No persistent global-mode condition exists. Guard caching/specialization remains blocked on effective-address invariance, alignment, all-entry and fault/atomicity proofs.'
j['required_tests'].append('Always-fenced variant requires preserved atomicity/tearing for aligned and unaligned noncrossing widths, host alignment/fault semantics and fault observation ordering; sharing remains allowed, never infer privacy.')
j['counts']['reconciliation_to_corpus']={'tso_diamonds':1474760,'other_bucket':126319,'context_PF_AF':64910,'historical_stack_selected':374824,'unproven_RBP':25735,'variable_stack_index':2525,'sum':2069073,'non_corpus':49,'elf_sum':2069122}
j['evidence']={str(x.relative_to(R)):{'sha256':hashlib.sha256(x.read_bytes()).hexdigest(),'bytes':x.stat().st_size} for x in D.iterdir() if x.is_file()};p.write_text(json.dumps(j,indent=2)+'\n');print('VALIDATED',validated,'OBJECTS',len(nobjects),'LOADS',dict(ext),'groups',j['counts']['by_direction_size'])
