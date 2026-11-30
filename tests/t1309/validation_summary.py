#!/usr/bin/env python3
"""Summarize a complete or live raw validation log; never infer movie end from flips."""
import argparse,collections,hashlib,json,re,time
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('run',type=Path);a=ap.parse_args();run=a.run
p=run/'qemu.log';data=p.read_bytes();text=data.decode(errors='replace');lines=text.splitlines()
messages=[];counts=collections.Counter();severity=collections.Counter()
for n,line in enumerate(lines,1):
 m=re.match(r'^([^()]+)\((ERROR|WARNING|PERFORMANCE|INFO) /',line)
 if m:
  key=m[1].strip();counts[key]+=1;severity[m[2]]+=1;messages.append({'line':n,'id':key,'severity':m[2]})
flips=[int(x) for x in re.findall(r'^RENDER_FLIP id=(\d+)',text,re.M)]
readbacks=list(run.glob('present-*.json'))
record={'run':str(run.resolve()),'snapshot_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'raw_log':str(p),'raw_log_bytes':len(data),'raw_log_snapshot_sha256':hashlib.sha256(data).hexdigest(),'layer_active_banner':'Khronos Validation Layer Active:' in text,'sync_active_banner':'Current Enables: VK_VALIDATION_FEATURE_ENABLE_SYNCHRONIZATION_VALIDATION.' in text,'loader_device_layer_inserted':'Inserted device layer "VK_LAYER_KHRONOS_validation"' in text,'devices':re.findall(r'T285_DEVICE name=([^\n]+)',text),'severity_counts':dict(severity),'message_id_counts':dict(counts),'message_locations':messages,'first_flip':flips[0] if flips else None,'last_flip':flips[-1] if flips else None,'readback_metadata_files':len(readbacks),'target_movie_path_mentions':text.count('GLO_Relay_LOAD.bik'),'movie_frame_advance_confirmed':False,'movie_end_confirmed':False,'target_end_DeviceLost_reproduced':False,'shader_labels':sorted(set(re.findall(r'(?:[fvc]s_0x[0-9a-fA-F]+|graphics_hash=[0-9a-fA-F]+|compute_hash=[0-9a-fA-F]+)',text))),'shader_instruction_address':None,'limitations':['Presentation flips do not establish movie decoder frame or end.','Messages retain Vulkan handles and shader labels in raw log; addresses and causality are not inferred.','Validation layer 1.3.275 may not recognize newer extension structures.','Full unfiltered qemu.log is authoritative, including all multiline warnings.']}
if (run/'result.json').exists():record['runtime_result']=json.loads((run/'result.json').read_text())
(run/'validation-summary.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items() if k not in ['message_locations','shader_labels','limitations']},indent=2))
