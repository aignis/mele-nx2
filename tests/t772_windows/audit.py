#!/usr/bin/env python3
"""Inspect an isolated Windows validation run; compare RGBA only as a regression."""
import argparse,hashlib,json,re
from pathlib import Path

def read(p):
 data=p.read_bytes()
 return data.decode('utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig',errors='replace')

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('run',type=Path)
 parser.add_argument('--control',type=Path,default=Path('/home/icasula/e1-t772-lavapipe-control'))
 args=parser.parse_args();receipt=json.loads(read(args.run/'receipt.json'))
 logs={str(p.relative_to(args.run)):read(p) for p in args.run.rglob('*') if p.is_file() and (p.suffix=='.log' or p.name=='t8b-native')}
 text='\n'.join(logs.values())
 messages=[{'file':name,'line':i+1,'text':line} for name,t in logs.items() for i,line in enumerate(t.splitlines()) if re.search('VUID-|Validation Error|UNASSIGNED-|DeviceLost|DEVICE_LOST|2080|GPU_Vendor|GPU_Model|GPU:|Insert instance layer|validation.*active',line,re.I)]
 images=[]
 for p in sorted(args.run.glob('*.rgba')):
  data=p.read_bytes();ref=args.control/p.name
  row={'file':p.name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
  if ref.exists():
   other=ref.read_bytes();row['control_sha256']=hashlib.sha256(other).hexdigest();row['same_bytes']=data==other
   if len(other)==len(data):row['changed_pixels']=sum(data[i:i+4]!=other[i:i+4] for i in range(0,len(data),4))
  images.append(row)
 result={'receipt':receipt,'execution_completed':receipt.get('exit')==0 and len(images)==3,
         'nvidia_2080ti_logged':bool(re.search('RTX.?2080.?Ti',text,re.I)),
         'validation_layer_logged':bool(re.search('Insert instance layer[^\n]*VK_LAYER_KHRONOS_validation',text,re.I)),
         'vuid_ids':dict(sorted(__import__('collections').Counter(re.findall(r'VUID-[A-Za-z0-9_-]+',text)).items())),
         'device_lost_logged':bool(re.search('DeviceLost|DEVICE_LOST',text)),
         'messages':messages,'images':images,
         'limits':['T420 f952 native video_core replay; no execution of guest CPU or reproduction claim for Switch72.',
                   'Core and synchronization validation enabled; GPU-assisted validation not enabled.',
                   'Frozen Linux control is regression evidence; OS, compiler, driver and validation instrumentation differ.',
                   'Clean NVIDIA validation would not exonerate Switch memory limits, EOS or NVK driver.'],
         'logs_sha256':{name:hashlib.sha256((args.run/name).read_bytes()).hexdigest() for name in logs}}
 (args.run/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k not in ['messages','logs_sha256','receipt','limits']},indent=2))
 if not(result['execution_completed'] and result['nvidia_2080ti_logged'] and result['validation_layer_logged']):raise SystemExit(1)

if __name__=='__main__':main()
