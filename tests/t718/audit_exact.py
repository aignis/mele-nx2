#!/usr/bin/env python3
"""Accredit exact requests and bounds without inventing run67 block occupancy."""
from pathlib import Path
import hashlib,json,re,subprocess
r=Path(__file__).resolve().parents[2]
raw=Path('/home/icasula/e4-ftp-20261128/nro67-build-4abe23229653034e2f0bdc56129dd92e/d926166547d3e4f1491cb4f221583ae5/t8-buffer.log')
fields=lambda line:dict(re.findall(r"([A-Za-z0-9_]+)=([^ ]+)",line))
lines=raw.read_text().splitlines();retry=fields(lines[-1])
denials=[fields(l) for l in lines if 'event=vkAllocateMemory ' in l][-12:]
assert all(d['admitted']=='0' and d['global_bytes']=='2337636352' and d['limit_bytes']=='2361393152' for d in denials)
assert sorted({int(d['size']) for d in denials})==[44761088,67108864]
assert retry['suballocations_freed']=='64' and retry['returned_to_driver']=='0'
assert retry['blocks_before']==retry['blocks_after']=='38'
assert retry['first']==retry['retry']=='-2' and retry['wait']=='0'
assert retry['kept_young']=='0'
bank=json.loads((r/'out/t718-exact/bank.json').read_text())
assert len(bank['runs'])==12
for row in bank['runs']:
 mode=row['mode'];safe='_safe_' in mode;wide='_64_' in mode
 expected=50331648 if safe and wide else 16777216 if safe else 0
 assert int(row['returned'])==expected
 assert int(row['result'])==(0 if safe and wide else -2)
 assert row['current_protected']=='1'
 assert int(row['requested'])==(67108864 if mode.endswith('large') else 44761088)
for f in ['t249_oom_retry.h','t514_budget.h','t718_image_recovery.h']:
 p='renderer/switch_videocore/diagnostics/'+f
 assert (r/p).read_bytes()==subprocess.check_output(['git','-C',str(r),'show','885e9288:'+p])
reg=json.loads((r/'out/t718/bank.json').read_text());assert len(reg['runs'])==10
receipt={'base':'885e92889c517e24e5069126df3cbdaa8ea9ae30','analysis':'fdfea9ae','recovery':'474e73ff','status':'PASS','run67':{'source':str(raw),'sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'retry':retry,'margin':23756800,'deficits':[21004288,43352064],'occupancy':'Unknown per-block layout, compatible holes, empty blocks and protected image counts. 38 blocks / 435 suballocations after drain do not determine any of these. No replay of actual occupancy claimed.'},'bank':bank,'regressions':reg,'limits':['Native lavapipe/VMA real allocations; controlled image occupancy, accounting-only baseline reserves remaining T514 capacity without allocating it.','Exact physical requests are dedicated buffers; failed run67 image descriptor and requirements unavailable.','Current image is protected in all recovery scenarios. Completion is controlled, not a real guest workload.','Fragmented cases free half the suballocations but no VkDeviceMemory. Protected cases free none.','Safe 32 MiB case retains one live and one empty 8 MiB block; returns 16 MiB, insufficient for either request. Safe 64 MiB returns 48 MiB and both subsequent requests succeed.','Existing empty_retained regression frees all images and retains 8 MiB until pool destruction. This mechanism is not proof an empty block existed in run67.','No demonstrated production fault warrants changing runtime; no cap increase, resource moves, NRO, FTP, physical capture or Bink changes.']}
out=r/'tests/t718/evidence';out.mkdir(exist_ok=True)
(out/'memory72.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS run67 bounds, twelve exact scenarios, ten preserved regressions; '+str(out/'memory72.json'))
