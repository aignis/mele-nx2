from pathlib import Path
import json,collections,csv,hashlib,struct
O=Path('/mnt/v/masseffect/me1-sw2/out/9060-site-classification');P=O.parent;anchors=[0x1625d00,0x1627200,0x1648010];sites=[json.loads(l) for l in (O/'sites.jsonl').open()];fns={f['entry']:f for l in (O/'decoded.jsonl').open() if (f:=json.loads(l))};edges=[json.loads(l) for l in (O/'direct-callgraph.jsonl').open()];bycaller=collections.defaultdict(list)
for e in edges:bycaller[e['caller']].append(e)
j=json.loads((P/'codex-imports/final/import_map.json').read_text());imap={x['guest_entry']:x for x in j['entries']};image=(P/'126-cpu-jumptable/guest_image.bin').read_bytes()
for e in j['entries']:
 pc=e['guest_entry'];assert image[pc:pc+2]==b'\xff\x25' and pc+6+struct.unpack_from('<i',image,pc+2)[0]==e['slot_vaddr']
(O/'import-binding.json').write_text(json.dumps(dict(metadata_sha256=hashlib.sha256((P/'codex-imports/final/import_map.json').read_bytes()).hexdigest(),metadata_image_hash_matches_selected_image=j['image_sha256']==hashlib.sha256(image).hexdigest(),exact_guest_plt_slot_pairs_verified=697,scope='Names supplied by fixed runtime map; 697 entry/slot pairs independently verified against selected guest image. Names do not certify working HLE.'),indent=2))
related=[];details=[]
for anchor in anchors:
 q=collections.deque([(anchor,[])]);seen={anchor};named=[]
 while q:
  node,path=q.popleft()
  f=fns.get(node)
  if f:
   for i in f['instructions']:
    if i.get('target') in imap:
     e=imap[i['target']];name=e.get('resolved_name') or e['symbol_name']
     named.append(dict(function=node,site=i['pc'],name=name,guest_entry=e['guest_entry'],slot=e['slot_vaddr'],depth=len(path),emitter_binding=e['emitter_binding']))
  if len(path)==2:continue
  for e in bycaller[node]:
   if e['callee'] not in seen:seen.add(e['callee']);route=path+[e];q.append((e['callee'],route));related.append(dict(anchor=anchor,direction='callee-from-anchor',function=e['callee'],distance=len(route),path=route))
 details.append(dict(anchor=anchor,named_import_calls=named,pad_api_calls=[e for e in named if e['name'].startswith('scePad')],semantic_confidence='high static pad-API identity; no runtime/player-control claim'))
exclude={s['function'] for s in sites};hits=[r for r in related if r['function'] in exclude]
(O/'anchor-functions.json').write_text(json.dumps(details,indent=2));(O/'anchor-forward-relations.json').write_text(json.dumps(related,indent=2));(O/'anchor-related-exclusions.json').write_text(json.dumps(hits,indent=2))
# Three bounded object-handle lookups are not code jump tables.
object_tables=[]
for fn in [0x1c8b2b0,0x1c8db60,0x1c8fab0]:
 f=fns[fn];ops=f['instructions'];base=next(m['ea'] for i in ops if i['op']=='LEA' for m in i.get('mem',[]) if 'ea' in m);assert ops[0]['text']=='AND EDI, 0x3ffff';domain=0x40000
 object_tables.append(dict(function=fn,table_base=base,index_mask=0x3ffff,finite_object_index_count=domain,table_span_end=base+8*domain,image_size=len(image),complete_table_in_image=base+8*domain<=len(image),sequence=[dict(pc=i['pc'],text=i['text']) for i in ops],classification='bounded index into object handles, followed by object-vtable dereference; not a finite code-target table',demonstrated_omitted_code_targets=0))
(O/'object-handle-tables.json').write_text(json.dumps(object_tables,indent=2));summary=json.loads((O/'summary.json').read_text());summary.update(anchor_forward_related_excluded_functions=len(set(h['function'] for h in hits)),anchor_forward_related_excluded_sites=sum(s['function'] in {h['function'] for h in hits} for s in sites),bounded_object_handle_tables=3,demonstrated_omitted_destination_relations=0,demonstrated_omitted_unique_targets=0)
# Join forward anchor provenance and mechanism-specific risk into review tables.
hitmap=collections.defaultdict(list)
for h in hits:hitmap[h['function']].append(h)
mechanisms={
 'object-vtable-like-dispatch':('runtime object/class identity unknown','class instances and exact vtable slot provenance'),
 'indexed-object-vtable-dispatch':('runtime object collection plus unknown vtable identity','collection population, handle/index values and class vtables'),
 'memory-callback-or-object-slot':('unproven memory function pointer or object slot','registration/store sites and allowed callable identities'),
 'fixed-address-pointer-cell':('fixed cell address does not fix its runtime contents','initialization, relocations and writes to the cell'),
 'forwarded-register-callback':('caller supplies callback identity','caller RSI argument and callback registration provenance'),
 'indeterminate-register-provenance':('reaching definition crosses block/call boundary or unsupported definition','predecessor-sensitive dataflow and actual target observations')}
for row in sites:
 row['anchor_forward_relations']=hitmap[row['function']]
 row['risk_mechanism'],row['needed_evidence']=mechanisms[row['category']]
 row['missing_translation_demonstrated']=False
function_records=[json.loads(l) for l in (O/'functions.jsonl').open()]
for r in function_records:
 r['anchor_forward_relations']=hitmap[r['function']]
 r['confidence']='mixed/unproven reaching definitions' if r['decode_errors'] or 'indeterminate-register-provenance' in r['categories'] else 'structural same-block provenance only; no runtime/semantic certification'
(O/'functions.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in function_records))
(O/'sites.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in sites))
for name in ['sites.csv','functions.csv']:
 with (O/name).open(newline='') as f:reader=csv.DictReader(f);keys=[k for k in reader.fieldnames if k not in ['anchor_forward_relations','risk_mechanism','needed_evidence','missing_translation_demonstrated'] and not (name=='functions.csv' and k=='confidence')];records=list(reader)
 extra=['anchor_forward_relations']+(['risk_mechanism','needed_evidence','missing_translation_demonstrated'] if name=='sites.csv' else ['confidence'])
 lookup={r['jump']:r for r in sites}
 with (O/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys+extra);w.writeheader()
  for r in records:
   own=int(r['function'],16);r['anchor_forward_relations']=json.dumps(hitmap[own],separators=(',',':'))
   if name=='functions.csv':r['confidence']=next(f['confidence'] for f in function_records if f['function']==own)
   if name=='sites.csv':
    site=lookup[int(r['jump'],16)]
    for key in extra[1:]:r[key]=site[key]
   w.writerow(r)
summary['anchor_forward_related_excluded_functions']=len({h['function'] for h in hits})
summary['initial_image_unique_candidate_targets']=len(set(c['initial_target'] for c in json.loads((O/'initial-target-candidates.json').read_text())))
summary['initial_image_candidates_already_global_entries']=sum(c['known_function_entry'] for c in json.loads((O/'initial-target-candidates.json').read_text()))
summary['risk_scope']='Mechanism/proof-gap classification; no observed crash probability, performance frequency or missing-translation claim.'
(O/'summary.json').write_text(json.dumps(summary,indent=2));print('anchor pad calls',[(hex(d['anchor']),[(hex(c['site']),c['name']) for c in d['pad_api_calls'] if c['depth']==0]) for d in details]);print('forward-related exclusions',len(hits),'functions',len(set(h['function'] for h in hits)));print('3 finite object indices are not code-target domains')
