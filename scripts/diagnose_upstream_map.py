"""Observe first mapping fault in isolated relink; never executes a submit."""
from pathlib import Path
import re, subprocess
import argparse,os,hashlib,json
parser=argparse.ArgumentParser();parser.add_argument('--historical',type=Path,required=True);parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--upstream',type=Path,required=True);parser.add_argument('--out',type=Path,required=True);a=parser.parse_args()
root=Path(__file__).resolve().parents[1];out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);hist=a.historical.resolve();src=root/'renderer/offscreen/upstream_map_diagnostic.cpp';u=a.upstream.resolve()
rsp=(hist/'upstream_submit.rsp').read_text();rsp=re.sub(r'/c "[^"]+"',lambda m:'/c "'+str(src)+'"',rsp);rsp=re.sub(r'/Fo"[^"]+"',lambda m:'/Fo"'+str(out/'diagnose.obj')+'"',rsp);rsp+=' /Od';(out/'compile-diagnose.rsp').write_text(rsp)
p=subprocess.run(['C:/Program Files/LLVM/bin/clang-cl.exe','@'+str(out/'compile-diagnose.rsp')],cwd=u/'build',capture_output=True,text=True);(out/'compile-diagnose.txt').write_text(p.stdout+p.stderr);print('compile',p.returncode,p.stderr[:800]);p.check_returncode()
rsp=(hist/'link.rsp').read_text();rsp=re.sub(r'/OUT:"[^"]+"',lambda m:'/OUT:"'+str(out/'diagnose.exe')+'"',rsp);rsp=rsp.replace('"'+str(hist/'upstream_submit.obj')+'"','"'+str(out/'diagnose.obj')+'"');rsp+=' /MAP:"'+str(out/'diagnose.map')+'"';(out/'link-diagnose.rsp').write_text(rsp)
p=subprocess.run(['C:/Program Files/LLVM/bin/lld-link.exe','@'+str(out/'link-diagnose.rsp')],cwd=u/'build',capture_output=True,text=True);(out/'link-diagnose.txt').write_text(p.stdout+p.stderr);print('link',p.returncode,p.stderr[:800]);p.check_returncode()
rows=[]
for address in [None,'0','0x400000']:
 env=os.environ.copy();env.pop('ME1_DIAG_MAP_ADDRESS',None)
 if address is not None:env['ME1_DIAG_MAP_ADDRESS']=address
 cmd=[str(out/'diagnose.exe'),str(a.capture.resolve()),'0']
 proc=subprocess.run(cmd,cwd=out,env=env,capture_output=True,text=True,timeout=60)
 label='capture' if address is None else address
 (out/(label+'.txt')).write_text(proc.stdout+proc.stderr)
 rows.append(dict(address=address,command=cmd,exit=proc.returncode,output=proc.stdout+proc.stderr));print(label,proc.returncode,proc.stdout,proc.stderr)
files=[src,Path(__file__),hist/'f32-offscreen.exe',hist/'upstream.lib',hist/'provenance.json',out/'diagnose.exe',out/'diagnose.map']
manifest=dict(scope='historical mapping reproduction only; no submits enabled',results=rows,files=[dict(path=str(x),sha256=hashlib.sha256(x.read_bytes()).hexdigest()) for x in files])
(out/'results.json').write_text(json.dumps(manifest,indent=2))
if [x['exit'] for x in rows] != [238,238,0]:raise RuntimeError('unexpected map diagnostic results')
