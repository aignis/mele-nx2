#!/usr/bin/env python3
"""Prepare the specified T61 profiles and pin 09b/T33 identity, without composing NROs."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
r=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--components',type=Path,required=True);p.add_argument('--rights',type=Path,required=True);p.add_argument('--telemetry-manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def raw(ref,path):return subprocess.check_output(['git','-C',str(r),'show',ref+':'+path])
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
base='ad4b4a71f0f16dbad3252dcfc5f277a14500013a';telemetry_ref='a436870e4f926064f3839e3d16cc28e936230ab9';integration24='61305f3f6296d7fb89b5074adbe4e08a44e513a3'
m=json.loads(a.telemetry_manifest.read_text());assert m['commit']==telemetry_ref and m['build_id']=='2841cac88f44499b90d66bc517a44cca';assert sha(m['nro']['path'])==m['nro']['sha256']=='203549e3ca0bc492445873fc52b973dccbc6f7493e2a222d37bdf251c5338ffc';assert sha(m['elf']['path'])==m['elf']['sha256']
assert subprocess.check_output(['git','-C',str(r),'rev-parse',telemetry_ref+'^{tree}'])==subprocess.check_output(['git','-C',str(r),'rev-parse',integration24+'^{tree}'])
rights=json.loads(a.rights.read_text());assert sha(rights['path'])==rights['sha256'] and rights['effective_process_mask']==63 and rights['session']=='mc-133d1bfcadde5840';assert 'process_mask=0x3f' in Path(rights['path']).read_text()
files=[]
for rel in ['runtime/switch/source/lift_session.c','runtime/switch/source/lift_session.h','runtime/switch/source/lift_profile_integration.c','runtime/switch/source/lift_vc_profile.h','runtime/switch/source/lift_audio_session.c']:
 assert (r/rel).read_bytes()==raw(telemetry_ref,rel),rel;files.append({'path':str(r/rel),'sha256':sha(r/rel)})
# Only port T24's attach connection into the ad4 NRO I/O; preserve native fd guards.
rel='runtime/switch/source/lift_nro_io.c';old=raw(base,rel).decode();current=(r/rel).read_text();reference=raw(telemetry_ref,rel).decode()
start='static void sampler_main(void *arg) {';end='\nvoid lift_profile_final('
def sampler(text):return text[text.index(start):text.index(end,text.index(start))]
assert sampler(current)==sampler(reference)
old_attach='        if (!lift_session_attach_path("sdmc:/me1/t8-upstream.log"))\n            svcOutputDebugString("LIFT_SESSION_UPSTREAM_FAILED",28);'
new_attach='        if (!lift_session_attach_path("sdmc:/me1/t8-telemetry.log"))\n            svcOutputDebugString("LIFT_SESSION_TELEMETRY_FAILED",sizeof("LIFT_SESSION_TELEMETRY_FAILED")-1);'
assert current==old.replace(old_attach,new_attach) and new_attach in reference
schema={'sampler_sha256':hashlib.sha256(sampler(current).encode()).hexdigest(),'09b_sampler_identical':True,'09b_attach_connection_identical':True,'native_fd_lock_and_TLS_preserved':True}
shared=[]
for rel in ['runtime/switch/source/lift_threads.c','runtime/bare/dispatch_guest.S','runtime/bare/guest_call.S','renderer/switch_videocore/abi/backend.cpp','docs/reports/t22-switch-two-core/corpus.json']:
 assert (r/rel).read_bytes()==raw(base,rel),rel;shared.append({'path':str(r/rel),'sha256':sha(r/rel)})
renderer=Path(m['library']['path']);assert sha(renderer)==m['library']['sha256'];shared.append({'path':str(renderer),'sha256':sha(renderer)})
# All renderer implementation files remain the ad4 tree. Its backend is also exactly 09b.
assert raw(base,'renderer/switch_videocore/abi/backend.cpp')==raw(telemetry_ref,'renderer/switch_videocore/abi/backend.cpp')
changed=subprocess.check_output(['git','-C',str(r),'diff',base,'--name-only','--','renderer'],text=True).strip();assert not changed,changed
source=r/'runtime/switch/source/lift_2c0.c';shared.append({'path':str(source),'sha256':sha(source)})
common={'base':base,'T33_rights':rights,'telemetry_09b':{'commit':telemetry_ref,'integration':integration24,'manifest':str(a.telemetry_manifest),'manifest_sha256':sha(a.telemetry_manifest),'build_id':m['build_id'],'nro_sha256':m['nro']['sha256'],'files':files,'schema':schema},'guest_selection':'unchanged ad4 native_select_mask: two lowest effective permitted bits; per-owner readbacks unchanged','renderer_09b':m['library'],'shared_inputs':shared,'coordination':'PENDING_T65_MUST_PASS_T37','T49_policy':{'path':str(r/'tests/t61_affinity/link-policy.json'),'sha256':sha(r/'tests/t61_affinity/link-policy.json')}}
component=json.loads(a.components.read_text());profiles=[]
for sdk in component['sdk_objects']:
 ordinal=sdk['service_ordinal_model_only'];name='shared-second-core' if ordinal==1 else 'services-third-permitted-core';cmd=sdk['command']
 v={'name':name,'common':common,'service_ordinal':ordinal,'guest_permitted_bit_ordinals':[0,1],'service_roles':['cp','pending_ops','audio'],'planned_example_for_process_mask_0x3f':{'guest_pool':'0x3','requested_services':hex(1<<ordinal),'service_cpu':ordinal},'runtime_grant':'PENDING_ACTUAL_SVC_QUERY_SET_READBACK_AND_CPU; no third-core execution was observed in historical log','unavailable':'set_rc=fffffffe in the unchanged 09b serialized role fields; lift_2c0_profile_available() returns 0; fatal sink persists before abort, no silent fallback','binder':{'logical':'lift_2c0.o','path':sdk['object'],'sha256':sdk['sha256'],'source':str(source),'source_sha256':sha(source),'flags':cmd[1:cmd.index('-c')]}}
 f=a.out/(name+'.json');save(f,v);profiles.append(f)
subprocess.run([sys.executable,'-B',r/'scripts/t61_check_affinity_pair.py','--a',profiles[0],'--b',profiles[1],'--out',a.out/'comparison.json'],check=True)
result={'status':'PASS_PREPARED_COMPARISON_ONLY','base':base,'profiles':[str(p) for p in profiles],'comparison':str(a.out/'comparison.json'),'09b_telemetry_exact':schema,'physical_evidence_scope':rights['scope'],'hardware_affinity_execution':'PENDING','only_variant_delta':'LIFT_T61_SERVICE_CORE_ORDINAL=1 versus 2, target-specific to lift_2c0.o; all shared code and inputs equal','no_nro_built':True,'ftp':'BLOCKED_T65_COORDINATION_MUST_PASS_T37_RACE','future_link_gate':'Apply the reused T49 control with tests/t61_affinity/link-policy.json to BOTH exact final ABI closures; compare final profile objects after common T65 integration.'};save(a.out/'result.json',result);print(json.dumps(result,indent=2))
