from pathlib import Path
import json,hashlib
r=Path('V:/masseffect/me1-sw2/out')
for folder in ['139-no-stack-dmb','140-no-corpus-dmb']:
 od=r/folder; p=od/'verification.json'; v=json.loads(p.read_text()); old=json.loads((od/'rejected-t1733/verification.json').read_text())
 assert v['task']=='T1744'
 for k in ['integration_reference','thor_protocol','upload_blockers','decision_767','input_recipe','preserved_archives_manifest']:
  if k in old:v[k]=old[k]
 v['rejected_attempt']='out/'+folder+'/rejected-t1733'
 v['link_options_comparison']='out/'+folder+'/link-options-comparison.json'
 v['checks']['effective_wrapper_consumers']='PASS' if (od/'wrapper-consumers.json').exists() else 'PENDING'
 p.write_text(json.dumps(v,indent=2))
 txt=(od/'rejected-t1733/INSTRUCCIONES.txt').read_text()
 for key in ['sha256','bytes']:
  txt=txt.replace(str(old['artifacts']['nro'][key]),str(v['artifacts']['nro'][key]))
 (od/'INSTRUCCIONES.txt').write_text(txt)
 print(folder,v['artifacts']['nro']['sha256'])
