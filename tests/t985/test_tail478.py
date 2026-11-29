"""Reject any tail other than the exact native478 writer allocation/content."""
from pathlib import Path
import argparse,subprocess,json,os
p=argparse.ArgumentParser();p.add_argument('--decoder',type=Path,required=True);p.add_argument('--payload',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(exist_ok=False,parents=True)
userdata=a.out/'userdata';userdata.mkdir();env=dict(os.environ,XDG_DATA_HOME=str(userdata))
b=a.payload.read_bytes();assert len(b)==3821
cases={'exact':b,'tail-difference':b[:-1]+bytes([b[-1]^1]),'extension-zero':b+b'\0','extension-nonzero':b+b'\1','truncate-tail':b[:-1],'truncate-body':b[:-2]}
results=[]
for label,data in cases.items():
 f=a.out/label;f.write_bytes(data);ret=subprocess.run([str(a.decoder),'meta',str(f)],text=True,capture_output=True,env=env);assert (ret.returncode==0)==(label=='exact'),(label,ret.stderr);results.append(dict(case=label,returncode=ret.returncode,stderr=ret.stderr))
(a.out/'result.json').write_text(json.dumps(results,indent=2)+'\n');print('PASS exact478 tail and five malformed inputs')
