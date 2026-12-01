from pathlib import Path
import json,re,hashlib,collections,csv,bisect
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/9060-site-classification');P=O.parent/'127-cpu-jumptables';raw=json.loads((P/'t1511/remaining-sites.json').read_text());image=(O.parent/'126-cpu-jumptable/guest_image.bin').read_bytes();assert hashlib.sha256(image).hexdigest()=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
meta=[json.loads(l) for l in (P/'functions.jsonl').open()];entries={x['Entry'] for x in meta};functions={};edges=[];errors=[];imports=json.loads((O.parent/'codex-imports/final/import_map.json').read_text());slots={x['slot_vaddr']:x for x in imports['entries']};import_entry={x['guest_entry']:x for x in imports['entries']}
for x in imports['function_patches']:
 if x['guest_identity'] in import_entry:slots[x['slot_vaddr']]=import_entry[x['guest_identity']]
for x in imports['pending_imports']:
 if x['vaddr'] not in slots:slots[x['vaddr']]=x
for l in (O/'decoded.jsonl').open():
 f=json.loads(l);functions[f['entry']]=f
 for i in f['instructions']:
  if i.get('error'):errors.append([f['entry'],i['pc'],i['text'],i['error']])
  if i.get('target') is not None and (i['op']=='CALL' or i['op']=='JMP' and i['target']!=f['entry']):
   if i['target'] in entries:edges.append(dict(caller=f['entry'],site=i['pc'],callee=i['target'],operation=i['op']))
anchors=[0x1625d00,0x1627200,0x1648010];reverse=collections.defaultdict(list)
for e in edges:reverse[e['callee']].append(e)
relations=collections.defaultdict(list);anchor_edges=[]
for anchor in anchors:
 q=collections.deque([(anchor,[])]);seen={anchor};relations[anchor].append(dict(anchor=anchor,distance=0,path=[]))
 while q:
  node,path=q.popleft()
  if len(path)==2:continue
  for edge in reverse[node]:
   route=[edge]+path;anchor_edges.append(dict(anchor=anchor,distance=len(route),**edge))
   if edge['caller'] not in seen:
    seen.add(edge['caller']);relations[edge['caller']].append(dict(anchor=anchor,distance=len(route),path=route));q.append((edge['caller'],route))
def hx(x):return hex(x)
def reg(s):
 if s in ['Reg(0)','RIP','EIP','']:return None
 if s.startswith('R') and (s[1:].isdigit() or s in ['RAX','RBX','RCX','RDX','RSI','RDI','RBP','RSP']):return s
 for full,aliases in {'RAX':['EAX','AX','AL','AH'],'RBX':['EBX','BX','BL','BH'],'RCX':['ECX','CX','CL','CH'],'RDX':['EDX','DX','DL','DH'],'RSI':['ESI','SI','SIL'],'RDI':['EDI','DI','DIL'],'RBP':['EBP','BP','BPL'],'RSP':['ESP','SP','SPL']}.items():
  if s in aliases:return full
 m=re.fullmatch(r'R(\d+)[BLW]',s)
 return 'R'+m[1] if m else None
def c(v):return ['const',v]
def add(a,b):
 if a[0]==b[0]=='const':return c(a[1]+b[1])
 if b==c(0):return a
 if a==c(0):return b
 return ['add',a,b]
def depth(a):return 0 if not isinstance(a,list) else (1 if a and a[0]=='mem' else 0)+max([depth(x) for x in a[1:] if isinstance(x,list)] or [0])
def pcs(a):
 if not isinstance(a,list):return []
 return ([a[2]] if a[0]=='mem' else [])+[p for x in a[1:] if isinstance(x,list) for p in pcs(x)]
def indexed(a):return isinstance(a,list) and (a[0]=='mul' or any(indexed(x) for x in a[1:] if isinstance(x,list)))
def addr(m,state):
 if 'ea' in m:return c(m['ea'])
 out=state.get(reg(m['base']),['input',m['base']]) if reg(m['base']) else c(0)
 if reg(m['index']):out=add(out,['mul',state.get(reg(m['index']),['input',m['index']]),m['scale']])
 return add(out,c(m['disp']))
def operands(i,state):
 result=[]
 for n,a in enumerate(i['args'] or []):
  m=next((m for m in i.get('mem',[]) if m['arg']==n),None)
  if m:result.append(['mem',addr(m,state),i['pc']])
  elif reg(a):result.append(state.get(reg(a),['input',reg(a)]))
  else:
   try:result.append(c(int(a,0)))
   except ValueError:result.append(['unknown',a])
 return result
byfn=collections.defaultdict(list)
for x in raw:byfn[int(x['function'][6:],16)].append(x)
def string_at(ea):
 if ea<0 or ea>=len(image):return None
 s=image[ea:ea+200].split(b'\0')[0]
 if len(s)<5 or len(s)>160 or any(x<32 or x>126 for x in s):return None
 return s.decode()
def roles(text):
 words=re.sub(r'([a-z])([A-Z])',r'\1 \2',text).lower();out=[]
 if re.search(r'\b(input|controller|gamepad|button|analog|axis|pad)\b',words) or 'scepad' in words:out.append('control-name-context')
 if re.search(r'\b(move|movement|walking|locomotion|velocity|sprint|pawn)\b',words):out.append('movement-name-context')
 if re.search(r'\b(load|loading|package|streaming|savegame|map|level)\b',words):out.append('loading-name-context')
 if re.search(r'scekernel(open|read|pread|lseek)|\bf(open|read|seek)\b|scefios',words):out.append('storage-io')
 if text=='input':out=['generic-input-string-only' if r=='control-name-context' else r for r in out]
 if 'Default image loader' in text:out=['image-loader-context' if r=='loading-name-context' else r for r in out]
 if text=='PxdManagerMapPage':out=['memory-map-context' if r=='loading-name-context' else r for r in out]
 return out
site_rows=[];function_rows=[];role_evidence=[];target_candidates=[];expanded=0;directimports=0
for own,rawsites in byfn.items():
 f=functions[own];insts=sorted({i['pc']:i for i in f['instructions']}.values(),key=lambda i:i['pc']);imap={i['pc']:i for i in insts};labels=set(f['labels']);evidence=[];nerrors=sum(bool(i.get('error')) for i in insts)
 for i in insts:
  if i.get('target') in imap:labels.add(i['target'])
  if i['op'].startswith('J') and i['pc']+i['len'] in imap:labels.add(i['pc']+i['len'])
  imp=None
  if i['op'] in ['CALL','JMP']:
   imp=import_entry.get(i.get('target'))
   for m in i.get('mem',[]):
    if m.get('ea') in slots:imp=slots[m['ea']]
   if imp:
    name=imp.get('resolved_name') or imp.get('name') or imp.get('nid');r=roles(name)
    if r:evidence.append(dict(site=i['pc'],kind='exact-import-identity',name=name,roles=r,confidence='high-identity; role-context-only'))
  for m in i.get('mem',[]):
   if 'ea' in m:
    text=string_at(m['ea'])
    if text and roles(text):evidence.append(dict(site=i['pc'],kind='direct-image-string-reference',address=m['ea'],name=text,roles=roles(text),confidence='low-semantic; exact-data-reference'))
 role_evidence.extend(dict(function=own,**e) for e in evidence)
 state={};block=own;perfn=[];wanted={int(r['jump'],16):r for r in rawsites}
 for i in insts:
  if i['pc'] in labels:state={};block=i['pc']
  vals=operands(i,state)
  if i['pc'] in wanted:
   original=wanted[i['pc']];assert i['op']=='JMP' and not i.get('error');ast=vals[0] if vals else ['unknown'];d=depth(ast);loadpcs=pcs(ast);isexpanded=bool(loadpcs and min(loadpcs)<original['context'][0][0]);expanded+=isexpanded;slot=None;imp=None;initial=None
   if ast[0]=='mem' and ast[1][0]=='const':
    slot=ast[1][1];imp=slots.get(slot)
    if 0<=slot<=len(image)-8:initial=int.from_bytes(image[slot:slot+8],'little')
   if imp:kind='fixed-import-slot';confidence='high-fixed-slot-identity';directimports+=1
   elif ast[0]=='const':kind='constant-target-path';confidence='same-basic-block-symbolic'
   elif indexed(ast):kind='indexed-object-vtable-dispatch' if d>=3 else 'indexed-memory-unbounded';confidence='same-basic-block-shape; no-code-target-domain'
   elif slot is not None:kind='fixed-address-pointer-cell';confidence='high-address; mutable-target-unproven'
   elif d>=2:kind='object-vtable-like-dispatch';confidence='same-basic-block-shape; object-type-unproven'
   elif d==1:kind='memory-callback-or-object-slot';confidence='same-basic-block-shape; callback-kind-unproven'
   elif 'forwarded' in original['reason']:kind='forwarded-register-callback';confidence='high-forwarding-identity'
   else:kind='indeterminate-register-provenance';confidence='insufficient-without-predecessor-state'
   rels=relations.get(own,[]);risk='unresolved-finite-domain'
   row=dict(function=own,jump=i['pc'],source=f['source'],category=kind,confidence=confidence,risk=risk,block_start=block,target_expression=ast,original_window_start=original['context'][0][0],expanded_before_original_window=isexpanded,load_provenance=loadpcs,anchor_relations=rels,semantic_roles=sorted({r for e in evidence for r in e['roles']}),role_evidence_count=len(evidence),decode_errors_in_function=nerrors,static_table_domain_proven=False,demonstrated_omitted_targets=[],fixed_slot=slot,import_name=(imp.get('resolved_name') or imp.get('name')) if imp else None,initial_image_pointer=initial,initial_pointer_is_known_entry=initial in entries if initial else False)
   if initial and initial<len(image):target_candidates.append(dict(function=own,jump=i['pc'],slot=slot,initial_target=initial,known_function_entry=initial in entries,execution_applicability='unproven: initial mutable image value, no write/relocation proof'))
   site_rows.append(row);perfn.append(row)
  dest=reg((i['args'] or [''])[0]);mem0=any(m['arg']==0 for m in i.get('mem',[]));op=i['op']
  if i.get('error'):state={};continue
  if op=='CALL':
   for r in ['RAX','RCX','RDX','RSI','RDI','R8','R9','R10','R11']:state.pop(r,None)
  elif op in ['CMPXCHG','CMPXCHG8B','CMPXCHG16B','MUL','DIV','IDIV','CQO','CWD','CDQ']:
   state.pop('RAX',None);state.pop('RDX',None)
  elif op=='XCHG':
   for a in i['args']:
    if reg(a):state.pop(reg(a),None)
  elif dest and not mem0 and op not in ['CMP','TEST','PUSH','JMP','BT'] and not op.startswith('J'):
   v=['unknown',op,i['pc']]
   if op in ['MOV','MOVABS'] and len(vals)>1 and i['args'][0]==dest:v=vals[1]
   elif op=='LEA' and i.get('mem') and i['args'][0]==dest:v=addr(i['mem'][0],state)
   elif op=='ADD' and len(vals)>1:v=add(vals[0],vals[1])
   elif op=='XOR' and len(i['args'])>1 and i['args'][0]==i['args'][1]:v=c(0)
   if depth(v)>10:v=['unknown','depth-limit',i['pc']]
   state[dest]=v
 cats=collections.Counter(x['category'] for x in perfn);function_rows.append(dict(function=own,excluded_sites=len(perfn),categories=dict(cats),source=f['source'],instruction_count=len(insts),decode_errors=nerrors,anchor_relations=relations.get(own,[]),semantic_roles=sorted({r for e in evidence for r in e['roles']}),evidence=evidence))
assert len(site_rows)==9060 and len(function_rows)==8923
counts=collections.Counter(r['category'] for r in site_rows);summary=dict(sites=9060,functions=8923,classification_counts=dict(counts),static_tables_accredited=0,demonstrated_omitted_destination_relations=0,demonstrated_omitted_unique_targets=0,unresolved_finite_target_domains=9060,initial_image_pointer_candidates=len(target_candidates),expanded_provenance_before_32_window=expanded,decode_errors=len(errors),decode_error_shape='228 original BMI/VEX comments unsupported by pinned x86asm: BEXTR 151, ANDN 36, BLSI 35, BLSR 6; state invalidated, no recovery claimed',anchor_related_site_counts={hex(a):sum(any(r['anchor']==a for r in s['anchor_relations']) for s in site_rows) for a in anchors},semantic_role_site_counts=dict(collections.Counter(r for s in site_rows for r in s['semantic_roles'])),semantic_evidence_items=len(role_evidence),scope='Static classification; no runtime hit counts, call frequencies, movement execution or completeness proof.')
(O/'sites.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in site_rows));(O/'functions.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in function_rows));(O/'summary.json').write_text(json.dumps(summary,indent=2));(O/'anchor-callsites.json').write_text(json.dumps(anchor_edges,indent=2));(O/'role-evidence.json').write_text(json.dumps(role_evidence,indent=2));(O/'initial-target-candidates.json').write_text(json.dumps(target_candidates,indent=2));(O/'decode-errors.json').write_text(json.dumps(errors,indent=2));(O/'direct-callgraph.jsonl').write_text(''.join(json.dumps(e,separators=(',',':'))+'\n' for e in edges))
def table(name,rows,keys):
 with (O/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
  for row in rows:
   w.writerow({k:(json.dumps(row.get(k),separators=(',',':')) if isinstance(row.get(k),(list,dict)) else hex(row[k]) if k in ['function','jump','site','caller','callee','anchor'] and isinstance(row.get(k),int) else row.get(k)) for k in keys})
table('sites.csv',site_rows,['function','jump','category','confidence','risk','block_start','expanded_before_original_window','fixed_slot','import_name','initial_image_pointer','initial_pointer_is_known_entry','semantic_roles','anchor_relations','source']);table('functions.csv',function_rows,['function','excluded_sites','categories','semantic_roles','anchor_relations','decode_errors','source']);table('anchor-callsites.csv',anchor_edges,['anchor','distance','caller','site','callee','operation']);print(json.dumps(summary),flush=True)
