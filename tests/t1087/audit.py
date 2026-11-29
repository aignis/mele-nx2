"""Reproduce the corpus boundary, captured-state consistency and thread attribution."""
from pathlib import Path
import json,struct,hashlib,re,subprocess,collections
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1087');O=R/'out/audit';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
cfg=json.loads((W/'cfg.json').read_text());blocks={b['Start']:b for b in cfg['blocks']};core=lambda a:0x605120<=a<0x6053af
entries=[];exits=[]
for b in blocks.values():
 for d in b['Succs'] or []:
  assert d in blocks,(hex(b['Start']),hex(d))
  if not core(b['Start']) and core(d):entries.append([b['Start'],d])
  if core(b['Start']) and not core(d):exits.append([b['Start'],d])
assert entries==[[0x6050d4,0x605120]] and exits==[[0x605340,0x6053af]]
seen=set();pending=[0x604f60]
while pending:
 a=pending.pop()
 if a in seen:continue
 seen.add(a);pending+=blocks[a]['Succs'] or []
assert seen==set(blocks),'unreachable decoded block requires review'
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_125.s');s=source.read_text();a=s.index('_fn_0x604f60:');b=s.index('.globl ',a);fn=s[a:b]
pcs=[int(x,16) for x in re.findall(r'// (0x[0-9a-f]+):',fn)];assert set(pcs)=={i['PC'] for b in blocks.values() for i in b['Instructions']} and len(pcs)==311
# No direct branch in the complete linked chunk may enter the core from another function.
for line in (s[:a]+s[b:]).splitlines():
 assert not re.search(r'\bb(?:\.[a-z]+)?\s+L_fn_0x604f60_loc_0x605[123]',line),line
subprocess.run(['aarch64-linux-gnu-as','-march=armv8.4-a',str(source),'-o',str(O/'reassembled.o')],check=True)
original=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/objects/code_125.o');assert sha(original)=='ecd1d3ea27cbed935d718663c9e3cfd01022e7db587646791a59b4e4aff5c7c6'
for n,p in [('original',original),('reassembled',O/'reassembled.o')]:subprocess.run(['aarch64-linux-gnu-objcopy','-O','binary','--only-section=.text',str(p),str(O/(n+'.text'))],check=True)
assert (O/'original.text').read_bytes()==(O/'reassembled.text').read_bytes()
def load(f):
 raw=f.read_bytes();r=struct.unpack_from('<32Q',raw,32);o=960;rs=[]
 for i in range(7):
  addr,n,ok=struct.unpack_from('<3Q',raw,o);o+=24;assert ok and n<=8192;rs.append((addr,raw[o:o+n]));o+=n
 assert o==len(raw)
 return r,rs
samples=[];P=W/'capture02/device'
for f in sorted(P.glob('*-0.bin')):
 r,a=load(f);t,b=load(f.with_name(f.name[:-5]+'1.bin'));assert 0<r[9]<=0xffffffff and t[9]==0
 assert 0<=t[19]-r[19]<8192 and 0<=t[12]-r[12]<=4096 and t[15]-r[15]==r[9].bit_count()*8
 allowed=[(r[12],t[12]),(r[15],t[15])]+[(a[3][0]+2*i,a[3][0]+2*i+2) for i in range(32) if r[9]&(1<<i)]
 for (addr,x),(addr2,y) in zip(a,b):
  assert addr==addr2
  assert all(u==v or any(lo<=addr+i<hi for lo,hi in allowed) for i,(u,v) in enumerate(zip(x,y))),'unexpected modified byte'
 for ranges in [a,b]:
  for i,(addr,x) in enumerate(ranges):
   for other,y in ranges[i+1:]:
    lo=max(addr,other);hi=min(addr+len(x),other+len(y))
    if lo<hi:assert x[lo-addr:hi-addr]==y[lo-other:hi-other],'inconsistent alias'
 samples.append(dict(file=f.name,tid=f.name.split('-')[1],ranges=allowed,mask=r[9],input_advance=t[19]-r[19],coefficient_bytes=t[12]-r[12],mask_bytes=t[15]-r[15]))
assert len(samples)==32 and len({x['tid'] for x in samples})==4
cross=[]
for i,a in enumerate(samples):
 for b in samples[i+1:]:
  if a['tid']==b['tid']:continue
  for lo,hi in a['ranges']:
   for lo2,hi2 in b['ranges']:
    if max(lo,lo2)<min(hi,hi2):cross.append([a['file'],b['file']])
assert not cross,'cross-thread sampled write ranges overlap'
elf=Path('/home/icasula/e1-t976-thor-calibration/out/t976/lift-host-t976');assert sha(elf)=='0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29'
nm=subprocess.check_output(['aarch64-linux-gnu-nm','-an',str(elf)],text=True);syms={l.split()[-1]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3};lo=syms['L_fn_0x604f60_loc_0x605120'];hi=syms['L_fn_0x604f60_loc_0x6053af'];profiles=[]
for run in ['p01A','p02A']:
 p=W.parent/'t993'/run;j=json.loads((p/'attribution.json').read_text());begin,end=[int(x['wall_ns']) for x in j['boundaries']];total=collections.Counter();hits=collections.Counter()
 for rec in (p/'samples.txt').read_text().split('sample:\n')[1:]:
  def g(k):
   m=re.search(r'^  '+k+r': (.+)$',rec,re.M);return m[1] if m else None
  if not begin<=int(g('time'))<=end:continue
  tid=int(g('thread_id'));total[tid]+=1
  if g('file')=='/data/local/tmp/me1-bank/lift-host-t976' and lo<=int(g('vaddr_in_file'),16)<hi:hits[tid]+=1
 profiles.append(dict(run=run,threads=[dict(tid=t,samples=n,core_samples=hits[t],roles=next(x['roles'] for x in j['threads'] if x['tid']==t)) for t,n in total.items()],principal_core_samples=hits[int(j['boundaries'][0]['tid'])]))
dispatch=Path('/home/icasula/e2-t897-equivalence/out/t899/integration-03/build/build/dispatch_gen_patched.c')
assert not any(core(int(x,16)) for x in re.findall(r'0x([0-9a-fA-F]+)',dispatch.read_text())), 'dispatcher exposes an interior core entry'
out=dict(dispatch_sha256=sha(dispatch),dispatch_interior_entries=0,task='T1087',function='0x604f60',core=['0x605120','0x6053af exclusive'],blocks=47,instructions=311,core_instructions=sum(core(i['PC']) for b in blocks.values() for i in b['Instructions']),entries=entries,exits=exits,source_sha256=sha(source),cfg_sha256=sha(W/'cfg.json'),linked_text_reproduced=True,snapshots=samples,cross_thread_sampled_write_overlap=cross,profiles=profiles,limits='Bounded snapshots and sampled addresses establish these 32 cases only; no global ownership proof, branch coverage proof or frame improvement follows. Original guest executes once. Replay uses separate anonymous arenas, never live guest memory. Prefetch hints have no architectural write effects.',state_changes='RAX advances through the compressed stream; R11 and EDX carry bit accumulator/count. R12 advances through coefficients, R15 through masks; selected 16-bit row words are updated. Repeated calls consume different stream state: no redundant-work or memoization claim.')
(W/'boundary.json').write_text(json.dumps(out,indent=2));print('AUDIT_PASS',len(samples),'states, 47 blocks, 186 core instructions')
