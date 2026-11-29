"""Exercise destination83 package admission and path fallback in host execution only."""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
def main():
 p=argparse.ArgumentParser();p.add_argument('--tree',type=Path,required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False)
 cmd=['g++','-std=c++20','-D__SWITCH__','-DT235_PACKAGE_HOST_TEST','-I'+str(a.tree),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/xxhash',str(ROOT/'tests/t985/package_reader.cpp'),'-o',str(a.out/'reader')]
 subprocess.run(cmd,check=True)
 bad=a.out/'bad-checksum';shutil.copytree(a.package,bad);f=bad/'native.tsv';s=f.read_text().splitlines();fields=s[2].split(chr(9));fields[2]='0'*32;s[2]=chr(9).join(fields);f.write_text(chr(10).join(s)+chr(10))
 rows=[]
 for label,pkg,mode in [('hit',a.package,'hit'),('wrong-profile',a.package,'wrong-profile'),('checksum',bad,'reject'),('absent',a.out/'absent','reject')]:
  ret=subprocess.run([str(a.out/'reader'),str(a.profile),str(pkg),mode],check=True,capture_output=True,text=True);rows.append(dict(case=label,log=ret.stderr))
 (a.out/'result.json').write_text(json.dumps(dict(status='PASS native83 admission/rejection and Select unknown-path fallback',scope='host header execution; no GPU or WarmUp/GetProgram runtime fallback validation',cases=rows,compiler=cmd),indent=2)+chr(10));print('PASS four package cases; GPU fallback pending')
if __name__=='__main__':main()
