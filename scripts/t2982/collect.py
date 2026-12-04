"""Collect the joint session only after the operator confirms all six runs ended.
All FTP goes through tools/sw2_ftp. Restoration is a separate reviewed step.
"""
import argparse, json, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--finished',action='store_true');p.add_argument('--tool',required=True);p.add_argument('--output',default='out/t2982/collection');a=p.parse_args()
if not a.finished:p.error('requires confirmation that the complete console session ended: --finished')
out=Path(a.output).resolve();out.mkdir(parents=True,exist_ok=False)
tool=str(Path(a.tool).resolve())
def run(*args):
 with (out/'commands.log').open('a') as log:
  subprocess.run([sys.executable,tool,*map(str,args)],check=True,stdout=log,stderr=subprocess.STDOUT)
run('ls-batch','/switch','--receipt',out/'switch-list.json')
listing=json.loads((out/'switch-list.json').read_text())['directories'][0]['entries']
files=['/switch/t2957-probe.log']+['/switch/'+n for n in listing if n.endswith('.log') and ('-start-' in n or n.startswith('r0v3-'))]
cmd=['read-batch','--output',str(out/'probes')]
for tree in ['/switch/drv0','/switch/gpu-timestamp','/switch/cpu132','/switch/logs/rex']:cmd+=['--tree',tree]
for f in files:cmd+=['--file',f]
run(*cmd)
run('get','/me1/runs',out/'runs')
manifest=json.loads((out/'runs/manifest.sha256.json').read_text())
assert manifest['complete'],'incomplete run download: do not restore or archive'
runs=sorted({'/'.join(f['remote'].split('/')[:5]) for f in manifest['files']})
(out/'runs-to-classify.json').write_text(json.dumps({'pending_runs':runs,'manifest':str(out/'runs/manifest.sha256.json'),'instruction':'Identify runs of this six-NRO session from metadata/content; archive only these completed runs with archive-batch --finished --item REMOTE=MANIFEST before restoration. Missing optional probe trees/files retain exact FTP errors in probes/receipt.json.'},indent=2)+'\n')
print('Collected; inspect probe receipt and classify completed runs before archival/restoration:',out)
