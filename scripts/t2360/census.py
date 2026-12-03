"""Read-only AF call census; freezes Go disasm blobs, checks emitted source hashes and scans linked BLs."""
from pathlib import Path
import argparse,bisect,collections,csv,gzip,hashlib,json,os,re,struct,subprocess
P=argparse.ArgumentParser();P.add_argument('--snapshot',type=Path,required=True);P.add_argument('--generator',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--skip-go',action='store_true');P.add_argument('--elf-only',action='store_true');a=P.parse_args()
R=Path('V:/masseffect/me1-sw2/out');A=R/'t2328-af-variant';E=R/'t2330-af/F3-AF-ME1-nx2.elf';a.out.mkdir(exist_ok=True,parents=True)
COMMIT='5e3f6dd163e0f550bd4fb2be3a10176e1fca93f3'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,x):(a.out/n).write_text(json.dumps(x,indent=2)+'\n')
# Verify raw snapshot blobs used to compile this census, including the complete disasm package.
paths=subprocess.check_output(['git','-C',str(a.generator),'ls-tree','-r','--name-only',COMMIT,'pkg/disasm','go.mod','go.sum'],text=True).splitlines();checks=[];overlay={'Replace':{}};frozen=a.out/'frozen';frozen.mkdir(exist_ok=True)
for p in paths:
 if not (p.endswith('.go') or p in ('go.mod','go.sum')):continue
 b=subprocess.check_output(['git','-C',str(a.generator),'show',COMMIT+':'+p]);h=hashlib.sha256(b).hexdigest();raw=frozen/p.replace('/','_');raw.write_bytes(b);overlay['Replace'][str(a.snapshot/p)]=str(raw);checks.append(dict(path=p,sha256=h,snapshot_sha256=sha(a.snapshot/p)))
dump('generator-blobs.json',dict(commit=COMMIT,checks=checks))
if not a.skip_go:
 overlay['Replace'][str(a.snapshot/'pkg/disasm/t2360_census_test.go')]=str(Path(__file__).with_name('census_test.go').resolve());dump('overlay.json',overlay)
 env=dict(os.environ,T2360_ROOT=str(A),T2360_IMAGE=str(R/'wt-yield/out/lift/guest_image.bin'),T2360_REASONS=str(a.out/'reasons.csv'))
 with (a.out/'go.log').open('w') as log:subprocess.run(['go','-C',str(a.snapshot),'test','-overlay',str(a.out/'overlay.json'),'./pkg/disasm','-run','^TestT2360Census$','-v','-count=1'],env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
if not a.elf_only:
 reasons={};duplicates=0
 with (a.out/'reasons.csv').open() as f:
  for r in csv.DictReader(f):
   key=(r['unit'],r['function'],r['pc']);v=(int(r['pf_mask']),int(r['af_mask']),r['pf_dead']=='true',r['af_dead']=='true')
   if key in reasons:assert reasons[key]==v;duplicates+=1
   reasons[key]=v
 counts=collections.Counter();cause=collections.Counter();mnemonics=collections.Counter();shapes=collections.Counter();candidates=collections.Counter();units=[]
 manifest=json.loads((A/'delivery-manifest.json').read_text());sourcehash={Path(x['member']).stem:x['source_sha256'] for x in manifest['targets']['switch']['objects']}
 with gzip.open(a.out/'sites.csv.gz','wt',newline='') as f:
  w=csv.writer(f);w.writerow(['unit','function','guest_pc','opcode','footprint','pf_causes','af_causes','pf_dead','af_dead','access_instructions'])
  for p in sorted((A/'sources').glob('code_*.s')):
   assert sha(p)==sourcehash[p.stem],p
   s=p.read_text();n=0
   fns=list(re.finditer(r'(?m)^_fn_0x([0-9a-f]+):$',s));fp=[m.start() for m in fns];insts=list(re.finditer(r'(?m)^    // 0x([0-9a-f]+): ([^\n]*)\n',s))
   for i,m in enumerate(insts):
    pc,desc=m.groups();fn=fns[bisect.bisect_right(fp,m.start())-1][1];body=s[m.end():insts[i+1].start() if i+1<len(insts) else len(s)];op=next(x for x in desc.split() if not (x.startswith(('Prefix(', 'REX')) or x in ('LOCK','REP','REPNE','REPE')));posts=body.split('bl _recomp_guest_context_v2')[1:]
    if not posts:continue
    pf,af,pd,ad=reasons[(p.stem,fn,pc)]
    for post in posts:
     aliasmatch=re.search(r'mov (x[0-9]+), x16\s*\n\s*ldp x16, x30',post);alias=aliasmatch[1] if aliasmatch else 'x16'
     fields=re.findall(r'(?:ld\w*|st\w*)[^\n]*\['+alias+r',[^\n]*',post)
     footprint=[]
     for ins in fields:
      off=re.search(r'#(0x[0-9a-f]+|[0-9]+)',ins);footprint.append(('read:' if ins.startswith('ld') else 'write:')+(off[1] if off else 'unknown'))
     footprint=','.join(footprint) or 'other';counts[footprint]+=1;shapes[';'.join(fields)]+=1;mnemonics[op]+=1;n+=1
     if 'write:0x9c' in footprint:cause['PF:'+str(pf)]+=1
     if 'write:0x9d' in footprint:cause['AF:'+str(af)]+=1
     if 'strb w2, [x6, #0x9c]' in fields:
      candidates['fpcompare_sites']+=1;candidates['pf_dead']+=pd;candidates['af_dead']+=ad;candidates['both_dead']+=pd and ad;candidates['either_dead']+=pd or ad
     w.writerow([p.stem,fn,pc,op,footprint,pf,af,pd,ad,';'.join(fields)])
   assert n==s.count('bl _recomp_guest_context_v2'),p
   units.append(dict(unit=p.stem,source_sha256=sha(p),calls=n))
 assert sum(counts.values())==538620
 dump('source-census.json',dict(footprints=counts,opcodes=mnemonics,cause_masks=cause,fpcompare=candidates,shapes=shapes,units=units))
else:
 cached=json.loads((a.out/'source-census.json').read_text());counts=cached['footprints'];mnemonics=cached['opcodes'];cause=cached['cause_masks'];candidates=cached['fpcompare'];shapes=cached['shapes'];units=cached['units'];manifest=json.loads((A/'delivery-manifest.json').read_text())
# Exact linked AArch64 BL destinations, restricted to code ranges by ELF mapping symbols.
b=E.read_bytes();shoff=struct.unpack_from('<Q',b,40)[0];sz,num,sti=struct.unpack_from('<HHH',b,58);ss=[struct.unpack_from('<IIQQQQIIQQ',b,shoff+i*sz) for i in range(num)];symbols=[];maps=collections.defaultdict(list)
for sec in ss:
 if sec[1]!=2:continue
 st=ss[sec[6]];strings=b[st[4]:st[4]+st[5]]
 for o in range(sec[4],sec[4]+sec[5],sec[9]):
  no,info,other,idx,val,size=struct.unpack_from('<IBBHQQ',b,o)
  if not no:continue
  name=strings[no:strings.index(0,no)].decode();symbols.append((val,name,size,idx))
  if name.startswith(('$x','$d')):maps[idx].append((val,name[1]))
mapfile=R/'t2330-af/F3-AF-ME1.map';ranges=[]
for line in mapfile.read_text().splitlines():
 m=re.match(r'^ \.text\s+(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s+(\S+)$',line)
 if m:
  start,size=int(m[1],16),int(m[2],16)
  if start and size:ranges.append((start,start+size,m[3]))
ranges.sort();rstarts=[r[0] for r in ranges]
target=next(v for v,n,z,idx in symbols if n=='_recomp_guest_context_v2');functions=sorted((v,n,z) for v,n,z,i in symbols if (z or n.startswith(('_fn_0x','fn_0x'))) and not n.startswith('$'));starts=[v for v,n,z in functions];linked=collections.Counter();hits=[];routes=collections.Counter()
def bytesat(addr,n):
 for sec in ss:
  if sec[1]!=8 and sec[3]<=addr and addr+n<=sec[3]+sec[5]:return b[sec[4]+addr-sec[3]:sec[4]+addr-sec[3]+n]
 raise AssertionError(hex(addr))
veneers={}
for v,name,z,idx in symbols:
 if 'recomp_guest_context_v2' not in name or v==target:continue
 if 'veneer' not in name.lower():continue
 words=struct.unpack('<III',bytesat(v,12));x,y,z=words
 if x&0x9f00001f==0x90000010 and y&0xffc003ff==0x91000210 and z==0xd61f0200:
  imm=((x>>29)&3)|(((x>>5)&0x7ffff)<<2);imm=imm-(1<<21) if imm&(1<<20) else imm;resolved=(v&~4095)+(imm<<12)+((y>>10)&4095)
 elif x&0xff00001f==0x58000010 and y==0xd61f0200:
  imm=(x>>5)&0x7ffff;imm=imm-(1<<19) if imm&(1<<18) else imm;resolved=struct.unpack('<Q',bytesat(v+imm*4,8))[0]
 else:raise AssertionError(('unrecognized context veneer',name,hex(v),[hex(w) for w in words]))
 assert resolved==target,(name,hex(resolved),hex(target))
 veneers[v]=dict(name=name,address=hex(v),target=hex(resolved),words=[hex(w) for w in words])
dump('veneers.json',list(veneers.values()))
for idx,sec in enumerate(ss):
 if not sec[2]&4:continue
 mm=sorted(set(maps[idx]))
 if not mm:
  assert sec[5]==0,('nonempty executable section missing mapping symbols',idx,sec)
  continue
 for j,(start,kind) in enumerate(mm):
  if kind!='x':continue
  end=mm[j+1][0] if j+1<len(mm) else sec[3]+sec[5]
  for at in range(start,end,4):
   word=struct.unpack_from('<I',b,sec[4]+at-sec[3])[0]
   if word&0xfc000000!=0x94000000:continue
   off=word&0x3ffffff;off=off-(1<<26) if off&(1<<25) else off
   dest=at+off*4
   if dest!=target and dest not in veneers:continue
   routes['direct' if dest==target else 'validated_veneer']+=1
   k=bisect.bisect_right(rstarts,at)-1;lo,hi,obj=ranges[k];assert lo<=at<hi,(hex(at),obj)
   k=bisect.bisect_right(starts,at)-1;v,name,size=functions[k]
   group='corpus' if re.search(r'/code_[0-9]+\.o$',obj) else obj.split('/')[-1];linked[group]+=1;hits.append(dict(address=hex(at),input=obj,nearest_symbol_hint=name,via=hex(dest)))
assert linked['corpus']==538620,linked
assert sum(linked.values())==538632,linked
byunit=collections.Counter(Path(r['input']).stem for r in hits if '/code_' in r['input']);assert all(byunit[r['unit']]==r['calls'] for r in units)
assert sum(byunit.values())==538620
dump('linked-calls.json',dict(elf=str(E),sha256=sha(E),target=hex(target),groups=linked,routes=routes,calls=hits))
dump('census.json',dict(task='T2360',generator=COMMIT,actual_AF_generator=manifest['generator'],elf_sha256=sha(E),source_total=sum(counts.values()),elf_total=sum(linked.values()),linked_groups=linked,linked_routes=routes,footprints=counts,shapes=shapes,opcodes=mnemonics,cause_masks=cause,reason_bits={'CALL':1,'RET':2,'mixed_local_external':4,'external_unknown':8,'architectural_reader':16,'unknown_instruction':32,'terminal':64},reason_scope='Bitsets are reachable conservative reasons after each instruction, not dynamic reads. Zero equals production dead flag; causes overlap. CALL is a boundary observer, not ABI death.',fpcompare_candidate=candidates,units=units,synthetic_sites_counted=0,production_call_barrier_removals_authorized=0,next_change='Gate fpCompareFlags PF/AF stores independently using existing post-instruction liveness; omit hostContext only when both dead. Preserve AXFLAG/NZCV. Requires equivalence and precise-fault/observer review; no CALL barrier change.',limits=['Static emitted call sites, not executed frequency.','Canonical writes are necessary state production, not proof a downstream architectural reader runs.','T2350 precise CALL-store counterexample retained; no observer exclusions established.','No generator emission, memory changes, game regeneration, NRO or benchmark.']))
print(json.dumps(dict(counts=counts,linked=linked,fpcompare=candidates,causes=cause),indent=2))
