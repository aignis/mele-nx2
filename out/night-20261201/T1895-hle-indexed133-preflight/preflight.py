from pathlib import Path
import json,hashlib,datetime,re,shutil
R=Path('V:/masseffect/me1-sw2');O=R/'out/night-20261201/T1895-hle-indexed133-preflight'; E=R/'out/night-20261201/hle-indexed-133'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def ref(p):return {'path':p.relative_to(R).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(n,d):(O/n).write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
base=R/'out/133-savedata-names-prepared';receipt=load(base/'receipt.json');recipe=load(E/'compose-recipe.json');prior=R/'out/night-20261201/N03-hle-indexed/preflight.json'
control={}
for key in ['NRO','ELF']:
 p=base/receipt[key]['name'];v=ref(p);v['expected']=receipt[key]['sha256'];v['matches']=v['sha256']==v['expected'];assert v['matches'];control[key]=v
inputs={k:receipt[k] for k in ['runtime','corpus','effective_archives','configs','test_preset_sha256']};save('control-inputs133.json',inputs)
objects=[]
for obj in recipe['objects']:
 n=obj['object'];p=E/('ON-'+n);cr=E/obj['compile_receipt'];rc=load(cr)
 assert obj['baseline_sha256']==receipt['runtime'][n]
 entry={'object':n,'baseline_sha256':receipt['runtime'][n],'candidate':ref(p),'compile_receipt':ref(cr),'receipt_object_sha256':rc['object']['sha256'],'matches_recipe_and_receipt':sha(p)==obj['candidate_sha256']==rc['object']['sha256'],'compile_returncode':rc['compile_returncode'],'release_status':'PRESENT_NOT_ACCEPTED_PENDING_CORRECTED_BANKS_AND_E1_READY','OFF_executable_sections_identical_reported':obj['OFF_executable_sections_identical'],'TLS_sizes_identical_reported':obj['TLS_sizes_identical']}
 assert entry['matches_recipe_and_receipt'];objects.append(entry)
lines={}
for name,patterns in {'dispatch.c':['extern unsigned hle_resolve133','extern uint64_t hle_dispatch_index133','static _Thread_local unsigned short nc_flags','if (nc_site[h]','nc_flags[h] = (unsigned short)','else call->result.value = hle_dispatch_index133'], 'shim.c':['uint64_t hle_dispatch_index133','unsigned hle_resolve133','uint64_t hle_dispatch_frame','hle_dispatch_body(name,args,&result,activation,0)']}.items():
 ls=(E/name).read_text().splitlines();lines[name]={'source':ref(E/name),'evidence':[{'line':i+1,'text':s} for i,s in enumerate(ls) if any(x in s for x in patterns)]}
ls=(E/'shim.c').read_text().splitlines();table=[{'line':i+1,'name':m[1],'id':int(m[2])} for i,s in enumerate(ls) if (m:=re.fullmatch(r'\{"([^"]+)",(\d+)\},',s))];assert len(table)==13
save('abi-evidence.json',{'sources':lines,'entries':table,'abi':{'new_symbols':['unsigned hle_resolve133(const char *)','uint64_t hle_dispatch_index133(const char *,const uint64_t *,LiftHleResult *,unsigned)'],'paired_objects_required':True,'public_existing_entries_preserved':['hle_dispatch','hle_dispatch_frame'],'unchanged_contracts':['LiftHleCall','LiftHleResult','HleServiceActivation','guest context ABI','provider order and savedata','service_lock and service_can_block'],'cache':'Existing per-thread nc_flags unsigned short bits12..15; low12 flags preserved; IDs0..12, zero fallback; key remains site+shim; no TLS allocation increase reported','mutex_ids':'6..9 retain name-based bodies; not direct mutex body optimization','no_historical_descriptor_abi':'Does not adopt historical HleImportDescriptor/hle_dispatch_indexed ABI from T1173'}})
save('recipe-snapshot.json',recipe)
d={'task':'T1895','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PREFLIGHT_COMPLETE_LINK_BLOCKED','composition_ready':False,'link_authorized':False,'control':control,'control_receipt':ref(base/'receipt.json'),'control_inputs':ref(O/'control-inputs133.json'),'reuse':{'T1771':ref(prior),'cpu_active_recipe':ref(R/'out/night-20261201/cpu-active-recipe.json'),'inherited':'Gate structure only; no repeated QEMU/check_nro/ISA/banks','rejected_parent':'T1771 N02 parent and frozen-inputs contain N01 corpus and N02 counter; cannot be used for isolated133','baseline_link_command':ref(base/'link-command.json')},'effective_recipe':ref(E/'compose-recipe.json'),'snapshot':ref(O/'recipe-snapshot.json'),'objects':objects,'abi':ref(O/'abi-evidence.json'),'pending':['E1 corrected paired same-prestate banks and explicit ready/accepted object package; existing bounded PASS not treated as approval','Bind corrected banks to these exact objects/provider or replace recipe and object hashes','At authorization, recheck baseline-selected inputs and replace only lift_dispatch.o/sw_libc_shims.o','Clean link with 554 ordered LOAD normalized against133, check_nro provenance diagnostic, incremental ISA/review, startup dossier'],'preserve':['133 exact control','133 dispatch_gen.o '+receipt['runtime']['dispatch_gen.o'],'133 corpus all objects','all other133 runtime/archive/config inputs','wrappers nvIoctl/nvIoctl2/pthread_create','profiler OFF and startup/UI','T1885 inactive and artifacts preserved'],'excluded':['I02','I07','TSO','flags','renderer'],'provenance':'PARTIAL_DIAGNOSTIC; inherited preserved by receipt hash, no global source-object claim; new receipts inspected, not independently accepted','existing_E1_test_identity':ref(E/'test-identity.json'),'execution':{'banks_repeated':False,'compilation':False,'link':False,'NRO':False,'FTP':False},'limits':['Hashes of control ELF/NRO and changed objects checked now; full baseline input rehash deferred until authorized composition','No readiness inferred from objects existing or recipe bounded PASS','No performance claim']}
save('preflight.json',d);print('preflight complete; control exact; two present objects pending acceptance; no link')
