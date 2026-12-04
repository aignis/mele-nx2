"""Pinned corrected CP consumer followed by existing native header decoder. No semantic replay."""
from pathlib import Path
import argparse,subprocess,types,hashlib,json
CONSUMER='710b2a0c03224c1e6bd57237045fe48040d547df'
DECODER='457f3ad12d79bcc46aa586ec118d6768219f74ec'
def module(repo,commit,path,name):
 b=subprocess.check_output(['git','-C',str(repo),'show',commit+':'+path])
 m=types.ModuleType(name);exec(compile(b,path,'exec'),m.__dict__)
 return m,hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--repo',type=Path,required=True);p.add_argument('--capture',type=Path,required=True)
 p.add_argument('--decoder',type=Path,required=True,help='Existing T2793 native/decode executable')
 p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 before=hashlib.sha256(a.capture.read_bytes()).hexdigest()
 c,ch=module(a.repo,CONSUMER,'scripts/t2851/consume.py','corrected_consumer')
 d,dh=module(a.repo,DECODER,'scripts/t2793/consume.py','native_headers')
 # Explicit dependency injection; historical modules and their pins remain untouched.
 d.load=lambda repo:c
 result=d.run(a.capture,a.repo,a.decoder)
 assert result['receipt']['consumer_schema']=='T2851_GDS_THREE_U64_ARGUMENTS'
 assert before==hashlib.sha256(a.capture.read_bytes()).hexdigest()
 result['selection']=dict(consumer_commit=CONSUMER,consumer_sha256=ch,decoder_commit=DECODER,decoder_sha256=dh,executable_sha256=hashlib.sha256(a.decoder.read_bytes()).hexdigest(),capture_sha256=before)
 a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
 print(result['status'],result['receipt']['consumer_schema'])
if __name__=='__main__':main()
