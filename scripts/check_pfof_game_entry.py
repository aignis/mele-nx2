"""WSL bounded game entry on full guarded on/off corpora. No performance claims."""
import argparse,hashlib,json,os,re,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--image',type=Path,required=True);a=p.parse_args()
stage=a.stage.resolve();out=stage/'game-entry';out.mkdir(exist_ok=False);results={}
for entry,entry_value in [('crt','0x80'),('block',None)]:
 for mode in ['on','off']:
  exe=stage/'corpus-evaluation'/mode/'link-ordered/lift-host';manifest=exe.parent/'linked-manifest.json';assert manifest.exists()
  env=os.environ.copy();env.pop('ME1_ENTRY',None);env.update({'ME1_HLE_LIMIT':'2000','ME1_STOP_AT_PLACEHOLDER':'1','ME1_GUEST_IMAGE':str(a.image.resolve())})
  if entry_value:env['ME1_ENTRY']=entry_value
  cmd=['qemu-aarch64-static','-cpu','max',str(exe)]
  with (out/(entry+'-'+mode+'.txt')).open('wb') as log:
   try:r=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=60);rc=r.returncode
   except subprocess.TimeoutExpired:rc='TIMEOUT'
  text=(out/(entry+'-'+mode+'.txt')).read_text(errors='replace')
  hles=re.findall(r'^HOST_HLE_CALL.*$',text,re.M)
  names=re.findall(r'^HOST_HLE_CALL (\S+)',text,re.M)
  # Retain the raw trace. Only compare name sequence, not clocks/host addresses.
  boundary=re.findall(r'^HOST_(?:STOP_AT_PLACEHOLDER|HLE_LIMIT|SUMMARY|BLOCK_DONE|ENTRY_DONE).*$',text,re.M)
  result={'exit':rc,'HLE_records':len(hles),'logged_HLE_names':names,'boundary':boundary[-3:],'binary_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'commands':cmd,'env':{k:env.get(k) for k in ['ME1_ENTRY','ME1_HLE_LIMIT','ME1_STOP_AT_PLACEHOLDER','ME1_GUEST_IMAGE']},'raw_log_sha256':hashlib.sha256((out/(entry+'-'+mode+'.txt')).read_bytes()).hexdigest(),'tail':text.splitlines()[-12:]}
  result['bounded_endpoint_reached']=bool(boundary) and rc in [0,40,41] and bool(re.search(r'^HOST_(?:ENTRY |BLOCK_ENTER)',text,re.M)) and 'HOST_CPU_UNSUPPORTED' not in text and 'HOST_FAULT' not in text
  results[entry+'-'+mode]=result
comparison={}
for entry in ['crt','block']:
 on,off=results[entry+'-on'],results[entry+'-off']
 comparison[entry]={'same_exit':on['exit']==off['exit'],'same_logged_HLE_names':on['logged_HLE_names']==off['logged_HLE_names'],'same_boundary':on['boundary']==off['boundary']}
passed=all(v['bounded_endpoint_reached'] for v in results.values()) and all(all(v.values()) for v in comparison.values())
(out/'results.json').write_text(json.dumps({'status':'BOUNDED_ENDPOINTS_MATCH' if passed else 'FAIL_OR_INCOMPLETE','comparison':comparison,'scope':'bounded full-game CPU entry smoke; no menu or visual correctness claim','modes':results},indent=2)+'\n')
print('BOUNDED_GAME_ENTRY', {k:{'exit':v['exit'],'HLE_records':v['HLE_records'],'boundary':v['boundary']} for k,v in results.items()},comparison)

if not passed:sys.exit(1)
