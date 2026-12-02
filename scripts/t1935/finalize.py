"""Read-only validation of artifacts, then write the scoped T1935 delivery index."""
from pathlib import Path
import json,hashlib,subprocess,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t1935-thor-sigill';D=O/'diagnostic';F=O/'corrected';B=R/'out/t1931-thor133'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text())
for folder in [D,F]:
 m=load(folder/'manifest.json');p=load(folder/'startup-proof.json');assert sha(m['binary']['path'])==m['binary']['sha256']==p['binary_sha256']
 assert p['launch_manifest_sha256']==sha(folder/'launch-manifest.json');assert p['startup_log_sha256']==sha(folder/'device/startup.log')
 assert p['device_capabilities_sha256']==sha(folder/'device-capabilities.txt')
 for x in m['corpus']+m['tables133']: assert sha(x['baseline133']['path'])==x['baseline133']['sha256']
 for x in m['unchanged_objects']: assert sha(x['retained_path'])==x['sha256']
 for path in folder.glob('*-receipt.json'):
  rec=load(path);body={k:v for k,v in rec.items() if k!='receipt_digest_sha256'}
  assert hashlib.sha256(json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()==rec['receipt_digest_sha256']
  assert rec['compile_returncode']==0
  for src in rec['sources']+rec['headers']:assert src['sha256_before']==src['sha256_after']==src['git_blob_sha256']
units=load(F/'unit-proof.json');assert units[0]['returncode'] in (-4,132) and all(x['returncode']==0 for x in units[1:])
for x in units:assert sha(Path(x['command'][x['command'].index('-o')+1]))==x['binary_sha256']
dm=load(D/'manifest.json');fm=load(F/'manifest.json');assert len(fm['provider_substitutions'])==1
sub=fm['provider_substitutions'][0];assert sub['old_path'] not in fm['link_command'] and sub['new_path'] in fm['link_command'];assert sha(sub['new_path'])==sub['new_sha256']
assert dm['corpus']==fm['corpus'] and dm['tables133']==fm['tables133'];assert len(fm['corpus'])==466
assert sha(dm['new_object']['path'])==dm['new_object']['sha256']
for x in fm['new_receipts']:assert sha(x['path'])==x['sha256']
dp=load(D/'startup-proof.json');fp=load(F/'startup-proof.json');assert dp['returncode']=='132' and len(dp['fatal_lines'])==1
line=dp['fatal_lines'][0];assert 'pc=0x00000000004ae550' in line and 'instruction=0x0000000000000001' in line
log=(F/'device/startup.log').read_text();assert 'HOST_HLE_CALL _init_env' in log and 'T1935_FATAL' not in log and 'HOST_BLOCK_FAULT signal=11' in log
assert fp['returncode']=='139'
attribution=load(D/'attribution.json');attribution['baseline1931_fault_pc_mapped_not_observed']='0x4ad1d0';attribution['object_text_offset']='0x314'
decoded=subprocess.check_output(['aarch64-linux-gnu-objdump','-d','--disassemble=pf_bridge',fm['binary']['path']],text=True);(F/'corrected-bridge.txt').write_text(decoded);assert 'add' in decoded and '#0x10' in decoded
original=R/'out/night-20261201/T1921-Thor133/manifest.json';archive='/home/icasula/e2-t1214-profiler/out/t1214/off/libguest_profiler_switch.a';archive_sha=sha(archive);assert archive_sha==load(original)['provider_receipt']['archives'][archive]
features=(D/'device-capabilities.txt').read_text();assert 'QCS8550' in features and ' flagm ' in features and ' flagm2 ' in features
result={'task':'T1935','status':'CAUSE_FIXED_EXECUTION_PASSED_FAULT_PC','attribution':attribution,'actual_device':{'model':'AYN Thor','soc_reported':'QCS8550','kernel_AT_HWCAP':'0xffbfffff','kernel_AT_HWCAP2':'0x26181','cpuinfo_flagm':True,'cpuinfo_flagm2':True,'source':'diagnostic/device-capabilities.txt','capability_failure':False,'reason':'Executed UDF metadata due to provider return ABI violation, not unsupported optional ISA.'},'referenceSwitch':{'archive':archive,'sha256':archive_sha,'source_repo':'/home/icasula/e2-t1214-profiler','source_commit':'9f3e300b5535c1493ac01b1fd783204652d9791f','remote_verified':True,'source_path':'runtime/switch/profiler/bridge.S','source_sha256':'3ce0f69c8a83dce84840a704ea95b59bd0ab0f40dae36bbb8175089867268e0e','historical_source_object_receipt':'NOT_CLAIMED; archived OFF instructions and new snapshot fixture establish return contract'},'provider_substitutions':fm['provider_substitutions'],'unit_proof':{'path':'corrected/unit-proof.json','sha256':sha(F/'unit-proof.json'),'negative_T1931':'SIGILL','referenceSwitch_OFF':'PASS','corrected_OFF':'PASS'},'variants':{x:{'manifest_sha256':sha(O/x/'manifest.json'),'binary':load(O/x/'manifest.json')['binary'],'startup_proof_sha256':sha(O/x/'startup-proof.json')} for x in ['diagnostic','corrected']},'passed_PC_evidence':{'guest_entry':True,'first_HLE':'_init_env','later_FIOS':True,'original_SIGILL_absent':True},'remaining':{'fault':'SIGSEGV','host_pc':'0x2a5a91c','symbol':'L_tso_done_84 in code_137.o','preceding_log':'Coalesced_INT.bin host open misses; causality not established','menu':False,'Normandy':False,'PSF':'unchanged unavailable','historical_provenance':'PARTIAL_RETAINED_BY_HASH','scope':'No renderer, sampling, clocks, Switch modifications or physical equivalence'},'disk':subprocess.check_output(['df','-h','/','/mnt/c','/mnt/v'],text=True)}
(O/'manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],'466 unchanged corpus; one corrected provider; QEMU and Thor gates verified')
