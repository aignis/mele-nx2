#!/usr/bin/env python3
from pathlib import Path
import json,re,sys,hashlib
out=Path(sys.argv[1]);rows=json.loads((out/'results.json').read_text());assert len(rows)==2;checks=[]
for row in rows:
 variant=row['variant'];events=(out/variant/'events.log').read_text().splitlines();expected=0 if variant=='baseline' else 1
 maps=[]
 for line in events:
  if not line.startswith('T98_MAP_ENTER'):continue
  fields=dict(re.findall(r'(\w+)=([^ ]+)',line));raw=int(fields['raw_r8'],0);frame=int(fields['frame_r8'],0);rbx=int(fields['rbx'],0);assert raw==frame and raw!=rbx;maps.append(dict(raw_r8=raw,frame_r8=frame,rbx=rbx,caller=int(fields['caller'],0),index_destination=raw,ring=int(fields['ring'],0),dwords=int(fields['dwords'],0)))
 assert maps and not row['failures'] and row['synthetic_submits']==0
 assert any(f'guest_rax={expected} ' in line for line in row['game_register_returns'])
 if variant=='routed':
  assert any('after=0x0 ' in line and 'ret=1 ' in line for line in row['map_frame_returns'])
  diagnostics=[line for line in events if line.startswith('T98_DIAGNOSTIC_MAP')];assert diagnostics and all('raw_r8_verified=1' in line and 'after=0 ' in line for line in diagnostics)
 assert row['stacks_before_kill']
 checks.append(dict(variant=variant,map_inputs=maps,guest_rax=expected,return_observed_after_real_hle_return=True,index_zero_observed=variant=='routed',game_dingdong_count=row['game_dingdong_count'],synthetic_submits=0,stop=row['stop'],backend_compute=row['backend_compute'],asc_cp_execution=False,stacks_before_kill=True))
result=dict(checks=checks,raw_r8_and_frame_agree=True,not_rbx=True,synthetic_import_calls=0,synthetic_submits=0,scope='real AArch64 game jump and actual T95 C bridge; compute endpoint is an explicitly identified CPU diagnostic model, not upstream GNM/Vulkan');(out/'abi-audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
