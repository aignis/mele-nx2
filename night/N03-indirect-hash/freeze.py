"""Freeze N03 exact N02 inputs + sole dispatch_gen.o replacement; no execution of link."""
import datetime,hashlib,json,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');P=R/'out/night-20261201/N02-indirect-counter';E=R/'out/night-20261201/indirect-hash';O=R/'out/night-20261201/N03-indirect-hash';O.mkdir(exist_ok=True,parents=True)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text('utf-8-sig'))
def item(p):return dict(path=str(p),sha256=sha(p),bytes=Path(p).stat().st_size)
def put(n,v):(O/n).write_text(json.dumps(v,indent=2)+'\n')
def resolve(p):return Path(p) if p.startswith('/') else R/p
v=read(P/'verification.json');rec=read(E/'compose-recipe.json');receipt=read(E/'compile-receipt.json');cmd=read(P/'link-command.json')
assert rec['objects_ready'] and rec['replace_only']=='dispatch_gen.o' and rec['parent']=='N02-indirect-counter'
assert sha(E/'dispatch_gen.o')==rec['object_sha256']==receipt['object']['sha256']
assert sha(E/'compile-receipt.json')==rec['receipt_sha256'] and sha(E/'results.json')==rec['results_sha256']
assert sha(P/'verification.json')==rec['parent_verification_sha256']
for a in v['artifacts'].values():assert sha(resolve(a['path']))==a['sha256']
parent_runtime=Path(cmd['cwd']);frozen=[];counts=dict(corpus=0,runtime=0,archives=0)
for input_index,x in enumerate(read(P/'frozen-inputs.json')):
 p=Path(x['path'])
 if 466<=input_index<532:
  p=parent_runtime/p.name;expected=rec['before_sha256'] if p.name=='dispatch_gen.o' else x['sha256'];counts['runtime']+=1
 else:
  expected=x['sha256'];counts['corpus' if input_index<466 else 'archives']+=1
 assert sha(p)==expected,str(p)
 frozen.append(item(p))
assert counts==dict(corpus=466,runtime=66,archives=14) and len(frozen)==546
put('frozen-inputs.json',frozen)
parent_map=resolve(v['artifacts']['map']['path']);loads=[x.strip() for x in parent_map.read_text().splitlines() if x.startswith('LOAD ')]
assert len(loads)==554;put('expected-loads.json',loads)
newcwd='/tmp/me1-build/t1785-N03';build='/mnt/v/masseffect/build/t1785-N03';target='N03-indirect-hash-ME1'
new=cmd['command'].copy()
for i,a in enumerate(new):
 if a.startswith('-Wl,-Map,'):new[i]='-Wl,-Map,'+build+'/'+target+'.map'
 elif i and new[i-1]=='-o':new[i]=build+'/'+target+'.elf'
normalize=lambda a:['MAP' if x.startswith('-Wl,-Map,') else 'OUTPUT' if i and a[i-1]=='-o' else x for i,x in enumerate(a)]
assert normalize(new)==normalize(cmd['command'])
for flag in ('--wrap=pthread_create','--wrap=nvIoctl','--wrap=nvIoctl2'):assert any(flag in a.split(',') for a in new)
put('link-command.json',dict(cwd=newcwd,command=new,execute=False))
changed=[dict(name='dispatch_gen.o',before=next(x for x in frozen if Path(x['path']).name=='dispatch_gen.o'),after=item(E/'dispatch_gen.o'))];put('selected-object.json',changed)
for n in ('compose-recipe.json','compile-receipt.json','results.json','transform-analysis.json','isa-object.json'):shutil.copy2(E/n,O/('producer-'+n))
evidence=[]
for n in ('verification.json','isa.json','review-final.txt','startup-review.txt','startup-dossier.json','bank-identity.json','link-command.json'):
 dst=O/'parent'/n;dst.parent.mkdir(exist_ok=True);shutil.copy2(P/n,dst);evidence.append(item(dst))
rsp=next(x[1:] for x in new if x.startswith('@'));assert len(Path(rsp).read_text().splitlines())==466
integration=subprocess.check_output(['git','-C','/home/icasula/e1-spin-fastpath/src','rev-parse','integration/me1'],text=True).strip()
result=dict(task='T1785',status='INPUTS_FROZEN_READY_FOR_E2_LINK',objects_ready=True,interface='N03-indirect-hash-preflight-v1',parent='N02-indirect-counter',parent_artifacts=v['artifacts'],integration_reference=dict(repository='/home/icasula/e1-spin-fastpath/src',ref='integration/me1',local_commit=integration,remote_identity='Not certified by this preflight; E2 verifies before delivery'),recipe=item(E/'compose-recipe.json'),frozen_inputs=item(O/'frozen-inputs.json'),counts=counts,substitution=changed,unchanged_inputs=545,link_command=item(O/'link-command.json'),corpus_response=item(Path(rsp)),expected_ordered_LOAD=item(O/'expected-loads.json'),LOAD_count=554,parent_evidence=evidence,reusable_producer_evidence=[item(p) for p in O.glob('producer-*')],staging=dict(cwd=newcwd,operations=['Create an empty staging directory; never reuse populated candidates','Verify every frozen input hash again immediately before link','Copy 66 runtime objects by basename into cwd, substituting only dispatch_gen.o from selected-object.json; verify copied hashes','Keep corpus response, all 466 corpus paths and all 14 archive paths byte-identical; verify response hash','Execute exact link-command.json from cwd with integration/me1 identity checked; no recompilation'],outputs=build,source_object_receipt_object_path='Receipt names /tmp/me1-build/t1781/dispatch_gen.o; durable copy in indirect-hash has identical SHA256'),expected_differences=dict(added_readonly_bytes=1048576,lookup_text_bytes_before=320,lookup_text_bytes_after=308,bss_before=16,bss_after=16,unchanged_row_relocations=75320,new_initializers_or_TLS=False,layout='RO addition, lookup text and unwind changes can move symbols, target pointers, section/segment addresses and padding after clean relink; compare relocated semantic identities, not raw final addresses',object_delta=rec['object_delta']),functional_options='Inherited N02 exactly: counter gate/cadence/reentry, N01 corpus barrier choices, ABI/cache/synchronization, startup/UI, wrappers, renderer, driver and clocks unchanged',post_link=['Require exact 554 LOAD ordered equality with expected-loads.json (relative runtime basenames retained)','Use same patch_replay_libgcc.py implementation and verify script identity before patching raw ELF','Reuse parent NACP bytes; elf2nro and check_nro with frozen script identities','Create startup/TLS/constructor/wrapper provider dossier, preserve declared relocation changes','Independent final ISA and functional review before upload'],limits=['PREFLIGHT ONLY; no clean-link, check_nro or final ISA PASS granted','Producer QEMU/ASan/UBSan/TSan/ABI banks reused by hash; not repeated','PARTIAL_DIAGNOSTIC inherited source-object provenance, not full source regeneration','No physical benefit measured; no FPS claim','No compilation, link, FTP or HLE dependency'],ftp=False)
tools=[]
for n in ('patch_replay_libgcc.py','check_nro.py'):
 src=Path('/mnt/v/masseffect/wt-e1-native-compose/scripts')/n;dst=O/'tools'/n;dst.parent.mkdir(exist_ok=True);shutil.copy2(src,dst);tools.append(item(dst))
for p in (Path(new[0]),Path('/opt/devkitpro/tools/bin/elf2nro'),Path('/opt/devkitpro/libnx/switch.specs')):tools.append(item(p))
result['tool_identities']=tools
result['parent_nacp']=v['artifacts']['nacp']
put('preflight.json',result);print('READY',counts,'554 LOAD; sole dispatch_gen.o replacement')
