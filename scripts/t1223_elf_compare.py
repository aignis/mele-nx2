#!/usr/bin/env python3
from pathlib import Path
import struct,json,hashlib,subprocess,collections,re,sys,os
ROOT=Path(__file__).resolve().parent
INPUT=ROOT.with_name('profiler84-inputs')
def digest_bytes(b):return hashlib.sha256(b).hexdigest()
def sha(p):return digest_bytes(Path(p).read_bytes())
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def elf(path):
 b=Path(path).read_bytes();assert b[:6]==b'\x7fELF\x02\x01'
 h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);assert h[1]==1 and h[2]==183
 sh=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])]
 def data(s):return b[s[4]:s[4]+s[5]] if s[1]!=8 else b''
 def string(tab,off):return tab[off:tab.index(b'\0',off)].decode(errors='replace')
 names=data(sh[h[13]]);sections=[]
 for i,s in enumerate(sh):sections.append(dict(index=i,name=string(names,s[0]),type=s[1],flags=s[2],address=s[3],size=s[5],align=s[8],entsize=s[9],data=data(s)))
 syms={};symbols=[]
 for i,s in enumerate(sh):
  if s[1] not in (2,11):continue
  tab=data(sh[s[6]]);table=[]
  for off in range(s[4],s[4]+s[5],s[9]):
   n,info,other,ndx,val,size=struct.unpack_from('<IBBHQQ',b,off)
   sym=dict(name=string(tab,n),bind=info>>4,type=info&15,other=other,section=sections[ndx]['name'] if ndx<len(sh) else str(ndx),value=val,size=size,ndx=ndx)
   table.append(sym);symbols.append(sym)
  syms[i]=table
 reloc=[]
 for i,s in enumerate(sh):
  if s[1] not in (4,9):continue
  target=sections[s[7]]
  for off in range(s[4],s[4]+s[5],s[9]):
   assert s[1]==4,'AArch64 REL unexpected'
   at,info,add=struct.unpack_from('<QQq',b,off);sym=syms[s[6]][info>>32];typ=info&0xffffffff
   if sym['bind']==0 and 0<sym['ndx']<len(sh):identity=['section',sym['section']];add+=sym['value']
   else:identity=['symbol',sym['name'],sym['bind'],sym['type'],sym['other']]
   reloc.append(dict(target=target['name'],alloc=bool(target['flags']&2),offset=at,type=typ,symbol=identity,addend=add))
 return dict(header=dict(machine=h[2],flags=h[7]),sections=sections,symbols=symbols,relocations=reloc)
def inventory(e):
 return [dict((k,v) for k,v in s.items() if k!='data')|dict(sha256=digest_bytes(s['data'])) for s in e['sections']]
def canonical_symbols(e):
 rows=[];excluded=[]
 nonalloc={s['name'] for s in e['sections'] if not s['flags']&2}
 for s in e['symbols']:
  if not s['name'] or s['type'] in (3,4) or s['section'].startswith('.debug') or (s['section'] in nonalloc and re.fullmatch(r'\$[xd](?:\..*)?',s['name'])):
   excluded.append(s);continue
  row={k:v for k,v in s.items() if k!='ndx'}
  if re.fullmatch(r'\$[xd](?:\..*)?',row['name']):row['name']=row['name'][:2]
  rows.append(row)
 return sorted(rows,key=lambda x:json.dumps(x,sort_keys=True)),excluded
def difference(a,b):
 ac=collections.Counter(json.dumps(x,sort_keys=True) for x in a);bc=collections.Counter(json.dumps(x,sort_keys=True) for x in b)
 return dict(original_only=[dict(item=json.loads(k),count=v) for k,v in (ac-bc).items()],rebuilt_only=[dict(item=json.loads(k),count=v) for k,v in (bc-ac).items()])
def compare(a,b):
 aa={s['name']:s for s in a['sections'] if s['flags']&2};bb={s['name']:s for s in b['sections'] if s['flags']&2}
 strict=[];material=[];empty=[]
 for name in sorted(aa.keys()|bb.keys()):
  x=aa.get(name);y=bb.get(name)
  if x is None or y is None:
   s=x or y;d=dict(section=name,kind='missing_section',side='rebuilt' if y is None else 'original',size=s['size'],align=s['align'],flags=s['flags']);strict.append(d)
   if s['size']==0:empty.append(d)
   else:material.append(d)
   continue
  for k in ['type','flags','address','size','align','entsize']:
   if x[k]!=y[k]:d=dict(section=name,kind=k,original=x[k],rebuilt=y[k]);strict.append(d);material.append(d)
  if x['data']!=y['data']:
   first=next((i for i,(p,q) in enumerate(zip(x['data'],y['data'])) if p!=q),min(len(x['data']),len(y['data'])))
   d=dict(section=name,kind='bytes',offset=first,original=x['data'][first:first+16].hex(),rebuilt=y['data'][first:first+16].hex());strict.append(d);material.append(d)
 syma,exca=canonical_symbols(a);symb,excb=canonical_symbols(b);sd=difference(syma,symb)
 ra=[r for r in a['relocations'] if r['alloc']];rb=[r for r in b['relocations'] if r['alloc']];rd=difference(ra,rb)
 nda=[r for r in a['relocations'] if not r['alloc']];ndb=[r for r in b['relocations'] if not r['alloc']]
 nonalloc=difference([s for s in inventory(a) if not s['flags']&2],[s for s in inventory(b) if not s['flags']&2])
 abi_a={s['name']:s['data'] for s in a['sections'] if s['name']=='.me1.cpuabi'};abi_b={s['name']:s['data'] for s in b['sections'] if s['name']=='.me1.cpuabi'}
 ok=not material and not sd['original_only'] and not sd['rebuilt_only'] and not rd['original_only'] and not rd['rebuilt_only'] and a['header']==b['header'] and abi_a==abi_b
 return dict(status='PASS_NORMALIZED' if ok else 'MISMATCH',loaded_section_differences=strict,material_loaded_differences=material,empty_section_presence_differences=empty,symbol_differences=sd,allocated_relocation_differences=rd,nonallocated_relocation_differences=difference(nda,ndb),excluded_symbols=dict(original=exca,rebuilt=excb),nonallocated_section_differences=nonalloc,original_sections=inventory(a),rebuilt_sections=inventory(b),abi_metadata_equal=abi_a==abi_b,header_equal=a['header']==b['header'])
def tool(path):
 p=Path(path).resolve();r=subprocess.run([str(p),'--version'],capture_output=True,text=True,check=True)
 return dict(path=str(p),sha256=sha(p),version=r.stdout+r.stderr)
def run():
 m=json.loads((INPUT/'compilation-manifest.json').read_text());receipts=ROOT/'receipts';receipts.mkdir(exist_ok=True)
 clang=Path('/usr/bin/clang-19');gcc=Path('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc');tools=dict(clang=tool(clang),gcc=tool(gcc),assembler=tool('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-as'))
 write(ROOT/'tools.json',tools)
 summary=[]
 for row in m['objects']:
  name=row['name'];src=INPUT/row['source']['relative_path'];original=INPUT/row['object']['relative_path'];dst=ROOT/'objects'/name
  assert sha(src)==row['source']['sha256'] and sha(original)==row['object']['sha256']
  overlay=row['recipe']=='t72_overlay'
  args=([str(gcc),'-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-MD','-MF',str(dst)+'.d','-c',str(src),'-o',str(dst)] if overlay else [str(clang),'--target=aarch64-none-elf','-march=armv8.5-a+rcpc','-MD','-c',str(src),'-o',str(dst)])
  reuse=name=='code_000.o' and dst.exists()
  if reuse:
   prior=json.loads((receipts/(name+'.json')).read_text())
   assert prior['source']['sha256']==sha(src) and prior['rebuilt']['sha256']==sha(dst)
   code=0
  else:
   assert not dst.exists(),'Refusing an unreviewed repeat: '+name
   r=subprocess.run(args,capture_output=True,text=True);code=r.returncode;(ROOT/'logs'/(name+'.log')).write_text(r.stdout+r.stderr)
  rec=dict(name=name,source=dict(path=str(src),sha256=sha(src)),original=dict(path=str(original),sha256=sha(original)),command=args,cwd=os.getcwd(),returncode=code,recipe='T72 documented invocation' if overlay else 'T837 available reconstruction recipe; original B1 invocation unknown',tool='gcc' if overlay else 'clang',reused_initial_probe=reuse,log='logs/'+name+'.log')
  if code==0:
   rec['rebuilt']=dict(path=str(dst),sha256=sha(dst));rec['byte_identical']=sha(original)==sha(dst);rec['comparison']=compare(elf(original),elf(dst))
  else:rec['comparison']=dict(status='ASSEMBLY_FAILED')
  rec['inputs_unchanged_after']=sha(src)==row['source']['sha256'] and sha(original)==row['object']['sha256'];assert rec['inputs_unchanged_after']
  write(receipts/(name+'.json'),rec)
  status=rec['comparison']['status'];summary.append(dict(name=name,status=status,byte_identical=rec.get('byte_identical',False),receipt='receipts/'+name+'.json'))
  if status!='PASS_NORMALIZED':
   write(ROOT/'first-mismatch.json',rec)
   print('FIRST_MISMATCH',name,'see first-mismatch.json',flush=True)
   break
  if len(summary)%50==0:print('COMPARED',len(summary),flush=True)
 counts=dict(collections.Counter(r['status'] for r in summary));write(ROOT/'receipt.json',dict(task='T1210 (verificaci?n del reensamblado)',input_manifest_sha256=sha(INPUT/'compilation-manifest.json'),script_sha256=sha(Path(__file__)),tools=tools,normalization=dict(loaded='Exact bytes, type, flags, size, address, entsize and alignment. Empty absent .data/.bss recorded separately; no material extent.',symbols='Ignore file and section-table symbols and symbols belonging to debug sections; ignore mapping symbols in nonallocated metadata sections (reported among excluded symbols); normalize AArch64 mapping-symbol suffixes only; retain value, size, bind, type, visibility and section.',relocations='Resolve symbol indices to identities; local defined symbols become section plus symbol value folded into RELA addend. Compare target section, offset, type, identity and addend as multisets; debug/nonallocated relocations reported separately.',nonallocated='Full inventory with hashes retained; .me1.cpuabi must match. Debug tables and table/index layout can differ without changing code.'),attempted=len(summary),expected=466,counts=counts,byte_identical=sum(r['byte_identical'] for r in summary),objects=summary,status='PASS_NORMALIZED' if len(summary)==466 and counts=={'PASS_NORMALIZED':466} else 'INCOMPLETE_OR_MISMATCH'))
 print('RESULT',len(summary),counts,flush=True)
if __name__=='__main__':run()
