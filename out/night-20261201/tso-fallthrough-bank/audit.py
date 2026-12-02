from pathlib import Path
import subprocess,json,re,hashlib,collections,struct,shutil,datetime
O=Path(__file__).resolve().parent;R=O.parents[2];T=Path('/tmp/me1-build/t1881');repo='/home/icasula/e1-spin-fastpath/src'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def put(n,j):(O/n).write_text(json.dumps(j,indent=2)+'\n')
g=json.loads((O/'generation.json').read_text());fun=json.loads((O/'functional.json').read_text());symbols={}
for l in (O/'symbols.log').read_text().splitlines():
 t=l.split()
 if len(t)==3:
  try: symbols[t[2]]=int(t[0],16)
  except ValueError: pass
ins={}
for l in (O/'objdump.log').read_text().splitlines():
 m=re.match(r'\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)',l)
 if m:ins[int(m[1],16)]=(int(m[2],16),m[3])
variants={v['name']:v for v in g['variants']};locations={};pairs=collections.defaultdict(dict)
for v in g['variants']:
 pairs[(tuple(v['shape']),v['rd'])][v['mode']]=v
 for op in v['ops']:locations[symbols[op['label']]]=(op['key'],v)
def sext(x,n):return x-(1<<n) if x&(1<<(n-1)) else x
def target(pc,w):
 if w&0x7e000000==0x36000000:return pc+4*sext((w>>5)&0x3fff,14)
 if w&0xfc000000==0x14000000:return pc+4*sext(w&0x3ffffff,26)
 return None
def trace(v,addr,stop=None):
 pc=symbols[v['name']];x7=0x1234;events=[];steps=[]
 for _ in range(24):
  w,dis=ins[pc];steps.append(pc)
  key=locations.get(pc,(None,None))[0]
  if pc==stop:
   assert key in ['plain','ordered'];return events+[(key,w)],steps
  if key=='add':x7=(addr+v['shape'][1]-1)&((1<<64)-1)
  elif key=='eor':x7^=addr
  elif key=='host':x7=0 # Host pointer not needed for control after this point.
  elif key in ['plain','ordered']:events.append((key,w))
  elif key=='fence' and w!=0xd503201f:events.append((key,w))
  elif key=='sign':events.append((key,w))
  if w==0xd65f03c0:return events,steps
  if w&0x7e000000==0x36000000:
   delta=target(pc,w)-pc;assert -32768<=delta<=32764 and delta%4==0
   take=((x7>>((w>>19)&31))&1)==((w>>24)&1)
   pc=target(pc,w) if take else pc+4;continue
  if w&0xfc000000==0x14000000:
   delta=target(pc,w)-pc;assert -134217728<=delta<=134217724 and delta%4==0
   pc=target(pc,w);continue
  pc+=4
 raise AssertionError(('loop/unrecognized CFG',v['name']))
trace_cases=0;mutants={};static_edges=[]
for (_,rd),modes in pairs.items():
 old=modes['old']
 # Independent width check: both actual memory instructions must access exactly N bytes.
 for mode in ['old','new','island']:
  v=modes[mode]
  for op in v['ops']:
   if op['key'] in ['plain','ordered']:
    word=ins[symbols[op['label']]][0]
    assert 1<<((word>>30)&3)==v['shape'][1],(v['name'],op['key'],'memory width mismatch',hex(word))
 # Exact same instruction words for each primitive/extension and arithmetic in all approved layouts.
 for mode in ['new','island']:
  v=modes[mode]
  for key in ['add','eor','host','plain','ordered','fence']+(['sign'] if old['shape'][2] else []):
   a=symbols[next(x['label'] for x in old['ops'] if x['key']==key)];b=symbols[next(x['label'] for x in v['ops'] if x['key']==key)];assert ins[a][0]==ins[b][0]
  ops={x['key']:symbols[x['label']] for x in v['ops']}
  assert ins[ops['test']][0]&0xff00001f==0x37000007
  slow=symbols[v['name']+'_slow'];want=symbols[v['island']] if v['island'] else slow
  assert target(ops['test'],ins[ops['test']][0])==want
  assert target(ops['return'],ins[ops['return']][0])==ops['done']
  if v['island']:assert target(want,ins[want][0])==slow
  # done RET is adjacent to final fast operation, so no additional fast skip branch.
  assert ops['done']==ops.get('sign',ops['ordered'])+4
  static_edges.append({'function':v['name'],'test_pc':ops['test'],'target':want,'delta':want-ops['test'],'slow_return_pc':ops['return'],'join':ops['done'],'island':v['island']})
 for a in list(range(32))+[2**64-32+i for i in range(32)]:
  ref,refpc=trace(old,a)
  for mode in ['new','island']:
   cand,pcs=trace(modes[mode],a);assert cand==ref
   if (((a+old['shape'][1]-1)&((1<<64)-1))^a)&16==0:
    assert not any(ins[pc][0]&0xfc000000==0x14000000 for pc in pcs)
   trace_cases+=1
  for mode in ['lost_fence','wrong_cond','lost_sign','lost_route','wrong_island']:
   if mode in mutants:continue
   altered,_=trace(modes[mode],a)
   if altered!=ref:mutants[mode]={'old':old['name'],'mutant':modes[mode]['name'],'guest':a,'reference':ref,'altered':altered}
assert len(mutants)==5
# Frozen instruction bytes from the six effective ELF133 samples.
contract=json.loads((O.parent/'tso-diamond-contract.json').read_text());frozen=[]
for group,sample in contract['samples'].items():
 d,n=group.split('_');n=int(n[:-1]);rd=sample['data_register_number']
 shape=('load',2,True,32) if group=='load_2B' else (d,n,False,64 if n==8 else 32)
 v=pairs[(shape,rd)]['old'];ops={x['key']:symbols[x['label']] for x in v['ops']}
 words=set(int(x,16) for x in sample['raw_words'].values())
 for key in ['add','eor','test','plain','host','ordered','fence']+(['sign'] if shape[2] else []):assert ins[ops[key]][0] in words,(group,key,hex(ins[ops[key]][0]))
 frozen.append({'sample':group,'function':v['name'],'keys_checked':['add','eor','test','plain','host','ordered','fence']+(['sign'] if shape[2] else [])})
# Every recorded signal PC must decode to its declared actual memory instruction.
witnesses=[]
for w in fun['fault_witnesses']:
 key,v=locations[w['pc']];assert key==('plain' if w['op']==1 else 'ordered');assert v['mode']==g['modes'][w['mode']]
 events,pcs=trace(v,w['guest'],stop=w['pc']);assert pcs[-1]==w['pc']
 witnesses.append(dict(w,label=next(x['label'] for x in v['ops'] if symbols[x['label']]==w['pc']),instruction=ins[w['pc']][1],prefix=events))
assert {w['mode'] for w in witnesses}=={0,1,2} and {w['signal'] for w in witnesses}=={7,11} and {w['op'] for w in witnesses}=={1,2}
r1=(O/'relocations-original-candidate.S.log').read_text();r2=(O/'relocations-slow-islands.S.log').read_text();assert 'R_AARCH64_TSTBR14' in r1 and 'R_AARCH64_JUMP26' in r2
# Actual assembler/linker relocation boundary controls, not masked immediates.
commit=json.loads((O/'prepublication.json').read_text())['commit'];ranges=[];sources={}
for p in [O/'range-a.S',O/'range-b.S',*O.glob('range-*.ld')]:
 blob=subprocess.check_output(['git','-C',repo,'show',commit+':'+str(p.relative_to(R))]);assert hashlib.sha256(blob).hexdigest()==sha(p);sources[p.name]=sha(p)
assert all(shutil.disk_usage(p).free>40*1024**3 for p in ['/mnt/c','/mnt/v','/tmp'])
for name in ['a','b']:
 cmd=['aarch64-linux-gnu-gcc','-c',O/f'range-{name}.S','-o',T/f'range-{name}.o'];p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/f'range-{name}-compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0
for delta in [-32772,-32768,32764,32768,2]:
 cmd=['aarch64-linux-gnu-ld','-T',O/f'range-{delta}.ld',T/'range-a.o',*([T/'range-b.o'] if delta!=2 else []),'-o',T/f'range-{delta}.elf'];p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/f'range-{delta}-link.log').write_text(p.stdout+p.stderr);accepted=delta in [-32768,32764];assert (p.returncode==0)==(accepted or delta==2)
 row={'delta':delta,'accepted':accepted,'command':list(map(str,cmd)),'rc':p.returncode,'diagnostic':p.stderr,'source_commit':commit}
 if accepted:
  q=subprocess.run(['qemu-aarch64-static','-cpu','max',str(T/f'range-{delta}.elf')],capture_output=True,text=True,timeout=10);assert q.returncode==0,(delta,q.stderr);row['taken_execution_exit']=q.returncode;row['elf_sha256']=sha(T/f'range-{delta}.elf')
  nm=subprocess.check_output(['aarch64-linux-gnu-nm',str(T/f'range-{delta}.elf')],text=True);ss={l.split()[2]:int(l.split()[0],16) for l in nm.splitlines() if len(l.split())==3};assert ss['target']-ss['branch_site']==delta
 elif delta==2:
  # GNU ld accepts an unaligned absolute symbol and truncates its low bits.
  dis=subprocess.check_output(['aarch64-linux-gnu-objdump','-d',str(T/f'range-{delta}.elf')],text=True)
  (O/'range-2-disassembly.log').write_text(dis)
  m=re.search(r'20004:\s+([0-9a-f]{8})',dis);assert m
  decoded=target(0x20004,int(m[1],16));assert decoded==0x20004 and decoded!=0x20006
  row.update(linker_accepted=True,independent_checker_accepted=False,intended_target=0x20006,decoded_target=decoded,executed=False,reason='Unaligned absolute target silently truncated to self-loop; final target equality/alignment gate rejects')
 else:assert 'relocation' in p.stderr.lower()
 ranges.append(row)
assert all(sha(O/n)==h for n,h in sources.items())
put('instruction-audit.json',{'status':'PASS_BOUNDED_ACTUAL_INSTRUCTION_TRACE','trace_cases':trace_cases,'preserved_primitive_words':True,'independent_all_form_memory_width_decode':True,'fast_extra_B':0,'frozen_samples':frozen,'edges':static_edges,'trace_mutants':mutants,'fault_PC_witnesses':witnesses,'TSTBR14_relocations':r1.count('R_AARCH64_TSTBR14'),'JUMP26_relocations':r2.count('R_AARCH64_JUMP26'),'limits':'Static walks of the actual linked instruction CFG, with predicate inputs; not a dynamic memory event logger or proof of ARM weak ordering.'})
put('range-tests.json',{'status':'PASS_REAL_LINK_RELOCATIONS','sources':sources,'source_commit':commit,'compile_commands':[['aarch64-linux-gnu-gcc','-c',str(O/f'range-{n}.S'),'-o',str(T/f'range-{n}.o')] for n in ['a','b']],'objects':{n:sha(T/f'range-{n}.o') for n in ['a','b']},'results':ranges,'island_capacity':'Concrete bank has72 certified test/return edges and36 island hops; no proof of available island gaps in real corpus.'})
print(json.dumps({'trace_cases':trace_cases,'trace_mutants':list(mutants),'fault_witnesses':len(witnesses),'range_controls':len(ranges)}))
