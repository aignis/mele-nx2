"""Prepare identities offline, then reduce the verified pending-run collection."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys
R=Path('V:/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t2634';O.mkdir(exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('--reduce',action='store_true');a=p.parse_args()
if not a.reduce:
 rows=[]
 for label,src in [('f4',R/'out/t2438-f4-switch/F4-ME1.nro'),('v1',R/'out/t2610-v1/F4-V1-ME1.nro'),('r1',R/'out/t2611/F4-R1-ME1.nro')]:
  with src.open('rb') as f:header=f.read(96)
  rows.append(dict(label=label,nro=str(src),build=header[64:80].hex(),bytes=src.stat().st_size,sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
 spec=dict(task='T2634',builds=rows,diagnostic_build=rows[-1]['build'],execution_gate='User must confirm R1 closed and FTP available; do not execute before confirmation. Collect all pending runs for exact build identities. All runs verified before any archive; no deletes.')
 (O/'batch.json').write_text(json.dumps(spec,indent=2)+'\n')
 cmd=[sys.executable,str(W/'tools/sw2_ftp'),'collect-batch',str(O/'batch.json'),'--output',str(O/'collection'),'--finished']
 (O/'prepared.json').write_text(json.dumps(dict(task='T2634',status='WAIT_USER_CLOSED_R1_AND_FTP',command=cmd,identities=rows,tool_prerequisite='tools/sw2_ftp and extractor reused from entrega/2623-sampler-tick; batch now supports three identities',comparison_gate='Clock matching alone does not prove view equivalence; no quantitative accepted comparison until same scene/window documented.'),indent=2)+'\n')
 print('PREPARED_NO_FTP',[(b['label'],b['sha256'][:8],b['build']) for b in rows])
else:
 receipt=json.loads((O/'collection/receipt.json').read_text());assert receipt['complete']
 outputs={}
 for label in ['f4','v1','r1']:
  manifest=O/'collection'/label/'manifest.sha256.json';target=O/(label+'-analysis.json')
  subprocess.run([sys.executable,str(W/'scripts/t2620/extract.py'),str(manifest),str(target)],cwd=R,check=True)
  outputs[label]=str(target)
 (O/'investigator-inputs.json').write_text(json.dumps(dict(task='T2634',receipt=str(O/'collection/receipt.json'),analyses=outputs,raw_logs={k:str(O/'collection'/k) for k in outputs},limits=['Retain crash/partial logs and original collection errors.','Match SAMPLER header ticks, stable endpoint clocks and documented scene windows; no equivalence inferred from clocks alone.']),indent=2)+'\n')
