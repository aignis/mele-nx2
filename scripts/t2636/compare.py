"""Compare ELF64 section payloads, symbolic relocations, symbols and disassembly.
No stripping or mutation of original or rebuilt objects.
"""
from pathlib import Path
import struct,json,hashlib,subprocess,difflib,collections
O=Path('/mnt/v/masseffect/me1-sw2/out/t2636');A=O.parent/'t2181-f2/libvideocore-f2.a';AR='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';OBJDUMP='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def elf(p):
 b=p.read_bytes();assert b[:6]==b'\x7fELF\x02\x01';h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);off,size,count,namesidx=h[6],h[11],h[12],h[13]
 raw=[struct.unpack_from('<IIQQQQIIQQ',b,off+i*size)for i in range(count)];sdata=lambda s:b[s[4]:s[4]+s[5]] if s[1]!=8 else b''
 strings=sdata(raw[namesidx]);z=lambda data,n:data[n:data.find(b'\0',n)].decode(errors='replace');sections=[]
 for i,s in enumerate(raw):sections.append(dict(index=i,name=z(strings,s[0]),type=s[1],flags=s[2],size=s[5],link=s[6],info=s[7],entsize=s[9],alignment=s[8],data=sdata(s)))
 symbols={};syms=[]
 for s in sections:
  if s['type']!=2:continue
  strs=sections[s['link']]['data'];items=[]
  for pos in range(0,len(s['data']),s['entsize']):
   name,info,other,idx,value,length=struct.unpack_from('<IBBHQQ',s['data'],pos);sn=sections[idx]['name'] if idx<len(sections)else str(idx);name=z(strs,name);items.append((name,info,other,sn,value,length));syms.append(items[-1])
  symbols[s['index']]=items
 reloc={}
 for s in sections:
  if s['type'] not in [4,9]:continue
  items=[]
  for pos in range(0,len(s['data']),s['entsize']):
   offset,info,addend=struct.unpack_from('<QQq',s['data'],pos);sym=symbols[s['link']][info>>32];items.append((offset,info&0xffffffff,sym,addend))
  reloc[s['name']]=items
 counts=collections.Counter(s['name'] for s in sections);seen=collections.Counter()
 for s in sections:
  name=s['name'];seen[name]+=1;s['key']=name+('#'+str(seen[name]) if counts[name]>1 else '')
 return sections,reloc,sorted(syms)
recipe=json.loads((O/'recipe.json').read_text());archive_before=sha(A);manifest=json.loads((O.parent/'t2611/archive.json').read_text());assert archive_before==manifest['baseline_sha256'];original=O/'originals';original.mkdir(exist_ok=True);details=O/'comparison';details.mkdir(exist_ok=True);rows=[]
for u in recipe['units']:
 name=u['unit'];old=original/name;new=O/name
 if not new.exists():continue
 if not old.exists():old.write_bytes(subprocess.check_output([AR,'p',str(A),name]))
 expected=next(x['old_sha256']for x in manifest['members']if x['member']==name);assert sha(old)==expected
 a,ar,asy=elf(old);b,br,bsy=elf(new);am={s['key']:s for s in a};bm={s['key']:s for s in b};diff=[]
 for n in sorted(set(am)|set(bm)):
  x,y=am.get(n),bm.get(n)
  if x and y and x['data']==y['data'] and (x['type'],x['flags'],x['size'],x['alignment'])==(y['type'],y['flags'],y['size'],y['alignment']):continue
  diff.append(dict(section=n,old_sha256=digest(x['data'])if x else None,new_sha256=digest(y['data'])if y else None,old_size=x['size']if x else None,new_size=y['size']if y else None,alloc=bool((x or y)['flags']&2),executable=bool((x or y)['flags']&4)))
 alloc=[d for d in diff if d['alloc']];code=[d for d in diff if d['executable']];relocation_diffs=[n for n in sorted(set(ar)|set(br))if ar.get(n)!=br.get(n)]
 row=dict(member=name,original_sha256=sha(old),rebuilt_sha256=sha(new),byte_identical=sha(old)==sha(new),changed_sections=diff,code_identical=not code,allocated_data_identical=not alloc,symbolic_relocations_identical=not relocation_diffs,relocation_diffs=relocation_diffs,symbols_identical=asy==bsy)
 row['changed_code_sections']=[d['section']for d in code]
 row['changed_alloc_sections']=[d['section']for d in alloc]
 row['classification']='BYTE_IDENTICAL'if row['byte_identical']else ('METADATA_ONLY'if not alloc and not relocation_diffs and asy==bsy else 'RUNTIME_RELEVANT_DIFFERENCES')
 if not row['byte_identical']:
  (details/(name+'.strings.diff')).write_text('')
  for path,label in [(old,'original'),(new,'rebuilt')]:
   p=subprocess.run([OBJDUMP,'-dr',str(path)],capture_output=True,text=True,check=True);(details/(name+'.'+label+'.asm')).write_text(p.stdout)
  oldasm=(details/(name+'.original.asm')).read_text().splitlines();newasm=(details/(name+'.rebuilt.asm')).read_text().splitlines()
  (details/(name+'.asm.diff')).write_text('\n'.join(difflib.unified_diff(oldasm,newasm,n=3)))
  for n in sorted(set(am)&set(bm)):
   x,y=am[n],bm[n]
   if x['data']!=y['data'] and x['flags']&2 and '.str' in n:
    (details/(name+'.strings.diff')).open('a').write(n+'\n'+'\n'.join(difflib.unified_diff(x['data'].decode(errors='replace').split(chr(0)),y['data'].decode(errors='replace').split(chr(0)),n=1))+'\n')
  (details/(name+'.symbols.json')).write_text(json.dumps(dict(old=asy,new=bsy),indent=2))
  (details/(name+'.relocations.json')).write_text(json.dumps(dict(old=ar,new=br),indent=2))
 (details/(name+'.json')).write_text(json.dumps(row,indent=2));rows.append(row);print(name,row['classification'],'code',row['code_identical'],'alloc',row['allocated_data_identical'],'relocs',row['symbolic_relocations_identical'],flush=True)
assert sha(A)==archive_before
counts=dict(collections.Counter(r['classification']for r in rows));result=dict(task='T2636',complete=len(rows)==11,source_commit=recipe['source_commit'],baseline_archive=dict(path=str(A),sha256=archive_before,matches_F4_T2611_manifest=True),recipe_sha256=sha(O/'recipe.json'),objects=rows,summary=counts,r3_scope=recipe['r3_recipe'],limits=['Object equality checks do not substitute physical graphics validation.','Only eleven R1 consumers rebuilt; R3-only consumers are explicitly outside this compilation.','Original F4 object source-to-object provenance is inherited, not regenerated.'])
(O/'comparison.json').write_text(json.dumps(result,indent=2));print(counts)
