#!/usr/bin/env python3
"""Compare component variants without treating a model as a console-ready pair."""
from pathlib import Path
import argparse,hashlib,json,sys
class PairError(ValueError):pass
def require(ok,why):
 if not ok:raise PairError(why)
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(a,b,model_only=False):
 require(a['common']==b['common'],'COMMON_INPUTS_DIFFER')
 require(a['service_ordinal']!=b['service_ordinal'],'AFFINITY_NOT_DIFFERENT')
 for value in [a['service_ordinal'],b['service_ordinal']]:require(type(value)==int and 1<=value<=63,'INVALID_SERVICE_ORDINAL')
 for item in a['common']['shared_inputs']:require(digest(item['path'])==item['sha256'],'SHARED_INPUT_HASH_CHANGED '+item['path'])
 for v in [a,b]:
  require(digest(v['binder']['path'])==v['binder']['sha256'],'BINDER_HASH_CHANGED')
  require(v['binder']['logical']=='lift_2c0.o','ONLY_AFFINITY_BINDER_MAY_DIFFER')
  require(v['binder']['source_sha256']==a['binder']['source_sha256'],'BINDER_SOURCE_DIFFER')
  require(digest(v['binder']['source'])==v['binder']['source_sha256'],'BINDER_SOURCE_HASH_CHANGED')
  flags=v['binder']['flags'];selector='-DLIFT_T61_SERVICE_CORE_ORDINAL='+str(v['service_ordinal'])
  require(flags.count(selector)==1,'WRONG_SELECTOR_FLAGS')
  v['normalized_flags']=[x for x in flags if x!=selector]
 require(a['normalized_flags']==b['normalized_flags'],'NON_AFFINITY_FLAGS_DIFFER')
 require(a['binder']['sha256']!=b['binder']['sha256'],'SDK_BINDERS_UNEXPECTEDLY_IDENTICAL')
 if not model_only:
  common=a['common'];rights=common.get('T33_rights');telemetry=common.get('telemetry_09b')
  require(rights and telemetry,'T33_AND_09b_EVIDENCE_REQUIRED')
  require(digest(rights['path'])==rights['sha256'],'T33_EVIDENCE_HASH_CHANGED')
  mask=rights['effective_process_mask'];require(type(mask)==int and mask>0,'INVALID_T33_MASK')
  require(mask.bit_count()>max(a['service_ordinal'],b['service_ordinal']),'INSUFFICIENT_EFFECTIVE_RIGHTS')
  require(telemetry['commit'] and len(telemetry['commit'])==40 and telemetry['files'],'09b_TELEMETRY_IDENTITY_REQUIRED')
  for item in telemetry['files']:require(digest(item['path'])==item['sha256'],'09b_TELEMETRY_HASH_CHANGED')
 return {'status':'PASS_MODEL_COMPARISON_ONLY' if model_only else 'PASS_PREPARED_COMPARISON_NOT_COMPOSITION',
         'only_component_delta':'service-core ordinal in lift_2c0.o; shared inputs and non-affinity flags equal',
         'model_only':model_only,'service_ordinals':[a['service_ordinal'],b['service_ordinal']],
         'common_inputs':a['common'],'binder_hashes':[a['binder']['sha256'],b['binder']['sha256']],
         'final_link_control':'Run the unchanged T49 control on BOTH exact composed Switch ELF/map/ABI closures, with the policy matching the accepted coordination mechanism.',
         'ftp':'BLOCKED_T65_COORDINATION_MUST_PASS_T37_RACE','scope':'Component preparation, not a final paired NRO or menu FPS result'}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--a',type=Path,required=True);p.add_argument('--b',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--model-only',action='store_true');args=p.parse_args()
 try:result=check(json.loads(args.a.read_text()),json.loads(args.b.read_text()),args.model_only)
 except (PairError,OSError,KeyError,ValueError) as e:args.out.write_text(json.dumps({'status':'REJECTED','reason':str(e)},indent=2)+'\n');print('REJECTED',e);return 1
 args.out.write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['ftp']);return 0
if __name__=='__main__':raise SystemExit(main())
