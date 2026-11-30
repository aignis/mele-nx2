"""Pin selected region and compare effective linked bytes, masking only ELF relocations."""
from pathlib import Path
import collections,csv,hashlib,json,re,shutil,struct,subprocess
W=Path('/mnt/v/masseffect/me1-sw2/out/t1189');J=json.loads((W/'analysis.json').read_text());plan=json.loads((W/'plan.json').read_text());O=W/'region';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def elf(path):
 b=Path(path).read_bytes();assert b[:6]==b'\x7fELF\x02\x01';off=struct.unpack_from('<Q',b,40)[0];ent,num,st=struct.unpack_from('<HHH',b,58);sh=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*ent) for i in range(num)];names=b[sh[st][4]:sh[st][4]+sh[st][5]]
 return b,{names[x[0]:].split(b'\0',1)[0].decode():x for x in sh}
def compare(obj,base):
 a,aa=elf(obj);b,bb=elf(W/'reference84-arm64');at=aa['.text'];bt=bb['.text'];raw=a[at[4]:at[4]+at[5]];start=bt[4]+base-bt[3];linked=b[start:start+len(raw)];masked=set();types=collections.Counter()
 for n,s in aa.items():
  if n!='.rela.text':continue
  for k in range(s[4],s[4]+s[5],s[9]):
   offset,info,addend=struct.unpack_from('<QQq',a,k);typ=info&0xffffffff;types[typ]+=1
   masked.update(range(offset,offset+(8 if typ in [257,260] else 4)))
 diffs=[i for i,(x,y) in enumerate(zip(raw,linked)) if x!=y and i not in masked]
 assert len(linked)==len(raw) and not diffs,(obj,len(diffs),diffs[:10])
 return dict(status='PASS',bytes=len(raw),relocation_masked_bytes=len(masked),compared_bytes=len(raw)-len(masked),relocation_types=dict(types),unmasked_mismatches=len(diffs),object_sha256=sha(obj))
objects=[]
for code in ['code_125','code_139']:
 o=next(o for o in J['effective_objects'] if Path(o['path']).stem==code);result=compare(o['path'],int(o['host_begin'],16));shutil.copyfile(o['path'],O/(code+'.o'));src=Path(o['path']).parents[1]/'sources'/(code+'.s');shutil.copyfile(src,O/src.name);objects.append(dict(**o,source_sha256=sha(src),linked_byte_comparison=result))
# Global and local symbol addresses in the ELF must match object symbol offset plus map contribution.
nm=(W/'symbols.txt').read_text();symbols={x.split()[-1]:int(x.split()[0],16) for x in nm.splitlines() if len(x.split())>=3};fn='_fn_0x604110';start=symbols[fn];end=symbols['_fn_0x6042a0']
obj=O/'code_125.o';raw=subprocess.check_output(['aarch64-linux-gnu-nm','-n',str(obj)],text=True);obj_syms={x.split()[-1]:int(x.split()[0],16) for x in raw.splitlines() if len(x.split())>=3 and x.split()[0]!='U'};base=int(objects[0]['host_begin'],16)
assert obj_syms[fn]+base==start
source=(O/'code_125.s').read_text();region=source[source.index(fn+':'):source.index('_fn_0x6042a0:')];labels=re.findall(r'^(L_fn_0x604110_loc_0x[0-9a-f]+):',region,re.M)
assert all(obj_syms[n]+base==symbols[n] for n in labels);assert '// 0x604298: RET' in region
subprocess.run(['aarch64-linux-gnu-objdump','-d','--start-address='+hex(start),'--stop-address='+hex(end),str(W/'reference84-arm64')],stdout=(O/'selected-linked-disassembly.txt').open('w'),check=True)
# Self and observed inclusive are distinct. No missing assembly ancestors are invented.
weights=[]
for r in J['profiles']:
 profiles={}
 for phase in ['full','gate30to150','post_seal','quiet_tail35s']:
  v=r['phases'][phase]['process'];n=dict(v['guest_self']).get(fn,0);inc=dict(v['guest_inclusive_lower_bound']).get(fn,0);p=n/v['samples']
  profiles[phase]=dict(self_samples=n,total_process_samples=v['samples'],observed_self_percent=100*p,observed_inclusive_samples_lower_bound=inc,max_process_CPU_reduction_if_only_these_self_instructions_free_percent=100*p,max_speedup_for_that_limited_model=1/(1-p))
 # The report01 completion must precede quiet tail, even using host launch time as conservative bound.
 overlap=(W/'capture01/report-commands.json').stat().st_mtime-(W/'capture02/execution.json').stat().st_mtime;assert overlap<15
 roles=collections.defaultdict(set)
 for l in (W/r['run']/'device/startup.log').read_text().splitlines():
  if l.startswith('T84_ROLE '):
   f=dict(re.findall(r'(\w+)=([^\s]+)',l));roles[f['tid']].add(f['slot'])
 threads=collections.Counter()
 for x in csv.DictReader((W/r['run']/'sampled-pcs.csv').open()):
  if x['guest_function']==fn:threads[x['tid']]+=int(x['samples'])
 weights.append(dict(run=r['run'],phases=profiles,threads=[dict(tid=t,slots=sorted(roles[t]),self_samples=n) for t,n in threads.items()]))
conclusion=dict(task='T1189',status='REPEATED_NEW_REGION_ATTRIBUTED',selected=dict(guest_begin='0x604110',guest_code_end_exclusive='0x604299',next_guest_function='0x6042a0',host_begin=hex(start),host_end_exclusive=hex(end),object='code_125.o',object_and_source_evidence=objects[0],guest_instructions=110,guest_calls=0,context_helper_call_sites=27,meaning='Bitstream decode loop inferred from shifts, TZCNT, table lookup and refill. Writes 64-byte output and commits bit buffer, stream cursor and bit count at RDX offsets 0,8,16. No symbol-level algorithm identity claimed.',conversion_boundaries='Whole function entry/RET; preserve caller ABI, guest stack, XMM/YMM zeroing, 32-bit zero extension, variable shift masks, memory ordering and live flags. Treat 0x604299..0x6042a0 as padding. Both output branches and refill paths need equivalence corpus. Original remains default.'),profiles=weights,polling=dict(region='0x6da3a0..0x6da540 code_139.o',caller='0x6da472',guest_return='0x6da477',import_site='0x1cf4a00',import_name='sceKernelUsleep',arg0='0x0',result='0x0',other_caller='0x6da4e2 -> 0x6da4e7',repeated_work='0x6da470..0x6da48e sleeps(0), reloads position RBX+0xa8, invokes virtual function [vtable+0x88], and repeats while virtual EAX is zero. A second loop checks RBX+0xd0. Consumed position RBX+0xa8 changes only after copy; no recorded values of these fields or virtual result.',evidence='Both profiles contain sparse post-seal HOST_WAIT_TRACE records pairing return PC, import and result. Counts are not CPU time.',remaining_blocker='No sampled association for each indirect dispatch to virtual target/result or polled address/value. Existing traces cover sleep return only; no safe wait-policy correction or share of all dispatcher CPU can be inferred.'),objects=objects,limits=['Native reference84 adaptation with VC mock and silent audio, no Switch performance claim.','The 2.5% self-only ceiling is for sampled process CPU and a model eliminating only that region self cost; it is not a bound on wall time/FPS, total callee savings, or unobserved caller costs. No >=15% improvement expected from this attributed self cost alone.','Inclusive counts overlap and assembly unwinding is incomplete. Context helper cost is separate and cannot be charged wholesale to the selected region.','Known report overlap during capture02 startup: bounded by '+str(overlap)+' host seconds; quiet_tail35s excludes first15s of both records and spans >34s. Full unfiltered records and phase weights retained.','Bank observer dominates principal CPU and is separately attributed, not game optimization credit. No emitter/runtime changes, comparisons of performance, FTP or Switch.'])
save(W/'conclusions.json',conclusion);print(json.dumps(dict(selected=conclusion['selected'],weights=weights),indent=2))
