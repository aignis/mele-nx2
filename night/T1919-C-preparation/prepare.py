from pathlib import Path
import json,subprocess,collections
R=Path('V:/masseffect/me1-sw2');O=R/'out/night-20261201/T1919-C-preparation'
def read(p):return json.loads((R/p).read_text(encoding='utf-8'))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2)+'\n',encoding='utf-8')
b=read('out/128b-on133-driver-profile-prepared/receipt.json');c=read('out/variant-C-profiler-only/compose-recipe.json');p=read('out/night-20261201/T1895-hle-indexed133-preflight/preflight.json')
base=read('out/night-20261201/H01-hle-indexed/parent-effective-inputs.json')
selected=[]
for name,d in b['delta']['runtime_objects_replaced'].items():
 selected.append({'target':name,'path':d['to_128_on_path'],'sha256_inherited':d['to_128_on_sha256'],'status':'REFERENCE_ON_PENDING_E1_EFFECTIVE_DELTA'})
selected.append({'target':'libguest_profiler_switch.a',**c['archive'],'status':'REFERENCE_C_ONLY_NOT_AUTHORIZED_FOR_OLD_LINK'})
inventory={}
for x in selected:
 path='/mnt/v/masseffect/me1-sw2/'+x['path']; key=x['target']
 raw=subprocess.check_output(['wsl','-d','Ubuntu','--','/usr/bin/llvm-nm-19','-g',path],text=True)
 (O/(key+'.nm.txt')).write_text(raw,encoding='utf-8')
 defs=[];undef=[]
 for line in raw.splitlines():
  a=line.split()
  if len(a)>=2:
   if a[-2]=='U':undef.append(a[-1])
   elif len(a)>=3 and len(a[-2])==1:defs.append(a[-1])
 inventory[key]={'defined':sorted(set(defs)),'undefined':sorted(set(undef)),'wrappers':sorted(set(v for v in defs+undef if v.startswith(('__wrap_','__real_'))))}
 if key.endswith('.a'):
  members=subprocess.check_output(['wsl','-d','Ubuntu','--','/usr/bin/llvm-ar-19','t',path],text=True).splitlines()
  inventory[key]['members']=members;inventory[key]['duplicate_members']=[k for k,v in collections.Counter(members).items() if v>1]
  assert not inventory[key]['duplicate_members']
save('symbols.json',inventory)
# Existing baseline metadata only: no rehash of inherited artifacts.
replacements={x['target']:x for x in selected}
entries=[]
for i,x in enumerate(base):
 name=Path(x['path']).name
 entries.append({'position':i,'baseline':x,'replacement_reference':replacements.get(name)})
save('entries.json',entries)
link=read('out/133-savedata-names-prepared/link-command.json')
save('baseline-link-command.json',link)
wrappers=read('out/night-20261201/H01-hle-indexed/wrapper-consumers.json')['parent']
summary={'task':'T1919','status':'PREPARATION_READY_WAITING_E1','link_authorized_now':False,'control':p['control'],'reuse':'T1895 hashes and banks accepted; no hashes or banks repeated','selected_references':selected,'baseline_entries':len(base),'entries_file':'entries.json','symbol_inventory':'symbols.json','baseline_wrapper_names':list(wrappers),'wrapper_consumer_evidence':'out/night-20261201/H01-hle-indexed/wrapper-consumers.json:parent','dictionary_reference':{'path':'out/128b-on133-driver-profile-prepared/'+b['dictionary']['name'],**b['dictionary'],'final_dictionary':'Regenerate from corrected final ELF; do not reuse old address map'},'preserve':['133 exact control ELF/NRO','466 corpus objects and barriers','baseline ordered LOAD positions except approved replacements','startup UI renderer driver configs','baseline wrappers and libraries except approved profiler archive'],'pending':['E1 corrected owner/A objects and effective recipe/compile receipts','reconcile corrected replacements against the four ON references','confirm final archive selected once; no standalone copies of its members','clean link; compare ordered baseline LOADs','check_nro and partial diagnostic provenance','startup dossier TLS constructors wrappers provider map and libgcc offsets','single review and parallel ISA after link/check_nro','physical capture not established'],'deduplication':'Replace archive at existing profiler slot, never append; retain four unique members once. Replace runtime by existing basename position, never append. Check actual selected archive members after link.','operations':{'link':False,'compile':False,'ftp':False}}
save('preflight.json',summary)
print('Prepared',len(entries),'baseline entries;',len(selected),'references;',sum(len(x['defined']) for x in inventory.values()),'defined symbols')
