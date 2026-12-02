"""Verify native133 delivery and retain canonical objects; no global133 equivalence."""
from pathlib import Path
import json,hashlib,shutil,subprocess,sys
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1931-thor133';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((O/'manifest.json').read_text());assert m['status']=='LINKED'
assert sha(m['binary']['path'])==m['binary']['sha256']
objects=O/'objects';objects.mkdir(exist_ok=True)
for x in m['new_objects']:
 rec=json.loads((O/x['receipt']).read_text());assert rec['compile_returncode']==0
 assert rec['object']['sha256']==x['sha256']==sha(x['path'])
 for src in rec['sources']+rec['headers']:assert src['sha256_before']==src['sha256_after']==src['git_blob_sha256']
 body={k:v for k,v in rec.items() if k!='receipt_digest_sha256'}
 assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rec['receipt_digest_sha256']
 target=objects/x['name'];shutil.copyfile(x['path'],target);x['retained_path']=str(target)
rows=json.loads((R/'out/night-20261201/T1921-Thor133/inputs133.json').read_text());tables={x['name'] for x in m['tables133']};new={x['name']:x for x in m['new_objects']}
aliases={'runtime_lift.o':'main.o','bare_guest_call.o':'guest_call.o','bare_dispatch_guest.o':'dispatch_guest.o','bare_bink_yield.o':'bink_yield.o','bare_oodle_hle.o':'oodle_hle.o'}
m['runtime133_disposition']=[]
for row in rows:
 if row['classification'].startswith('CORPUS_') or row['name'] not in json.loads((R/'out/night-20261201/T1921-Thor133/manifest.json').read_text())['provider_receipt']['runtime']:continue
 name=row['name'];replacement=aliases.get(name,name)
 if name in tables:action='RETAINED_EXACT_HASH_NO_HISTORICAL_RECEIPT'
 elif replacement in new:action='REPLACED_BY_RECEIPTED_LINUX_PROVIDER'
 elif name=='lift_fixed720_probe.o':action='DISABLED_TELEMETRY_NATIVE_RET'
 else:action='EXCLUDED_SWITCH_PROVIDER_NOT_CLAIMED_EQUIVALENT'
 m['runtime133_disposition'].append({'baseline_name':name,'baseline_sha256':row['baseline133']['sha256'],'action':action,'replacement':replacement if replacement in new else None})
assert len(m['runtime133_disposition'])==66
base=json.loads((R/'out/night-20261201/T1921-Thor133/manifest.json').read_text())
m['archive133_disposition']=[{'path':p,'sha256':h,'action':'NOT_LINKED_PLATFORM_REPLACED_OR_CAPABILITY_EXCLUDED'} for p,h in base['provider_receipt']['archives'].items()];assert len(m['archive133_disposition'])==14
for x in m['corpus']+m['tables133']:assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
for x in m['selected_link_inputs']:assert sha(x['path'])==x['sha256']
symbols=(O/'symbols.txt').read_text();assert ' T me1_pad_get_buttons' in symbols and ' T getenv' in symbols and ' T __clock_gettime' in symbols
proof=json.loads((O/'startup-proof.json').read_text()) if (O/'startup-proof.json').exists() else None
if proof:
 assert proof['binary_sha256']==m['binary']['sha256'];assert sha(O/'device/startup.log')==proof['startup_log_sha256'];m['startup_proof']='startup-proof.json';m['scope']['guest_entry_reached']=proof['milestones']['HOST_ENTRY _fn_0x80'];m['scope']['boot']=False
m['verification']={'new_object_receipts':len(m['new_objects']),'exact_corpus':466,'runtime_dispositions':66,'archive_dispositions':14,'historical_provenance':'PARTIAL_RETAINED_BY_HASH','global133_PASS':False,'startup_collected':bool(proof)}
abi=(O/'cpu-abi.log').read_text();assert 'CPU_ABI_PASS objects=467' in abi
m['verification']['cpu_abi']='PASS_466_corpus_plus_host_context'
m['verification']['cpu_abi_log_sha256']=sha(O/'cpu-abi.log')
m['disk']=subprocess.check_output(['df','-h','/','/mnt/c','/mnt/v'],text=True)
(O/'manifest.json').write_text(json.dumps(m,indent=2)+'\n')
index={'task':'T1931','manifest_sha256':sha(O/'manifest.json'),'binary':m['binary'],'verification':m['verification'],'startup':proof,'receipt_sha256':{x['receipt']:sha(O/x['receipt']) for x in m['new_objects']}}
(O/'delivery.json').write_text(json.dumps(index,indent=2)+'\n');print(json.dumps(m['verification']))
