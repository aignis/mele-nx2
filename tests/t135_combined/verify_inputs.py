#!/usr/bin/env python3
"""Validate all object/member provenance with a memory cap; no relink or QEMU."""
from pathlib import Path
import argparse,json,resource,sys,os
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));import e2_abi_inventory as abi
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--abi',type=Path,required=True);p.add_argument('--memory-mib',type=int,default=3072);a=p.parse_args();resource.setrlimit(resource.RLIMIT_AS,(a.memory_mib*1024*1024,a.memory_mib*1024*1024))
os.environ['PATH']='/opt/devkitpro/devkitA64/bin:'+os.environ['PATH']
e=a.root;o=a.abi
required=['lift_threads.c','lift_2c0.c','lift_profile_integration.c','lift_session.c','runtime_lift.c','lift_videocore_bridge.c']
sources=[n+'='+str(e/'runtime/switch/source'/n) for n in required]+['platform.cpp='+str(e/'renderer/switch_videocore/platform.cpp')]
layout=abi.layout_snapshot([],[],sources)
for logical_root in ['runtime/switch/source','runtime/bare','renderer/switch_videocore/include','renderer/switch_videocore/abi']:
 part=abi.layout_snapshot([str(e/logical_root)],[],[])
 for header in part['headers']:header['logical']=logical_root+'/'+header['logical']
 layout['headers'].extend(part['headers'])
abi.save(o/'final-layouts.json',layout)
result=abi.verify(json.loads((o/'original-catalog.json').read_text()),json.loads((o/'registry.json').read_text()),layout,require_link_receipt=False);result['resource_limit_mib']=a.memory_mib;abi.save(o/'provenance-verification.json',result);print('PROVENANCE_VERIFIED_FINAL_RELINK_PENDING',result['providers'],result['compiled_providers'],result['inherited_project_providers'],flush=True)
