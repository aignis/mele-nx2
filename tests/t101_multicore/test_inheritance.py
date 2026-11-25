#!/usr/bin/env python3
"""Positive inherited renderer proof and negative member/header/consumer controls."""
from pathlib import Path
import argparse,copy,json,sys
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
p=argparse.ArgumentParser();p.add_argument('--boundary',type=Path,required=True);p.add_argument('--catalog',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);b=json.loads(a.boundary.read_text());cat=json.loads(a.catalog.read_text());row=next(x for x in cat['providers'] if x.get('member')=='backend.cpp.o');entry={'project_inheritance':{'boundary':str(a.boundary),'boundary_sha256':abi.sha(a.boundary)}};cache={};abi.verify_project_inheritance(row,entry,cache);results=[{'case':'positive_184_inherited_members','status':'PASS'}]
for selected in cat['providers']:
 if selected['kind']=='member' and selected['path']==b['candidate_archive'] and selected['member']!='platform.o':abi.verify_project_inheritance(selected,entry,cache)
def reject(label,selected,proof):
 try:abi.verify_project_inheritance(selected,proof,{})
 except abi.AbiError as e:results.append({'case':label,'status':'PASS','rejection':str(e)})
 else:raise AssertionError('negative control accepted '+label)
changed=copy.deepcopy(row);changed['sha256']='0'*64;reject('changed_member_hash',changed,entry)
changed=copy.deepcopy(row);changed['member']='unknown.o';reject('unknown_member',changed,entry)
changed=copy.deepcopy(entry);changed['project_inheritance']['boundary_sha256']='0'*64;reject('changed_boundary',row,changed)
changed=copy.deepcopy(b);fixture=a.out/'changed-header.h';fixture.write_bytes(Path(changed['headers'][0]['path']).read_bytes()+b'\n/* changed */\n');changed['headers'][0]['path']=str(fixture);changed['headers'][0]['sha256']=abi.sha(fixture);proof=a.out/'changed-header-proof.json';abi.save(proof,changed);reject('changed_header',row,{'project_inheritance':{'boundary':str(proof),'boundary_sha256':abi.sha(proof)}})
changed=copy.deepcopy(b);changed['unchanged_sources'].pop();proof=a.out/'omitted-source-proof.json';abi.save(proof,changed);reject('omitted_source',row,{'project_inheritance':{'boundary':str(proof),'boundary_sha256':abi.sha(proof)}})
changed=copy.deepcopy(b);changed['shared_runtime_header_consumers'][changed['changed_header']].append('renderer/switch_videocore/abi/backend.cpp');proof=a.out/'unrebuilt-consumer.json';abi.save(proof,changed);reject('unrebuilt_header_consumer',row,{'project_inheritance':{'boundary':str(proof),'boundary_sha256':abi.sha(proof)}})
abi.save(a.out/'result.json',{'status':'PASS','results':results});print('PROJECT_INHERITANCE_CONTROLS_PASS')
