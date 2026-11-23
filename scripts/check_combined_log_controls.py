"""Reproduce independent-review log cases and strict-format CLI controls; synthetic only."""
import argparse,hashlib,json,shutil,subprocess,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--review',type=Path,required=True);p.add_argument('--stage',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);root=Path(__file__).resolve().parents[1];build=(a.stage/'build-id.txt').read_text().strip();h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();records=[]
def check(name,path,accepted,origin):
 cmd=[sys.executable,str(root/'scripts/check_combined_game_log.py'),str(path),'--build-id',build]
 r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(out/(name+'.txt')).write_bytes(r.stdout)
 assert r.returncode==(0 if accepted else 1),(name,r.returncode,r.stdout)
 if accepted:assert json.loads(r.stdout)['status']=='CPU_PROGRESS_ONLY'
 else:assert b'COMBINED_LOG_FAIL' in r.stdout
 records.append({'case':name,'input_sha256':h(path),'origin':origin,'accepted':accepted,'exit':r.returncode,'output_sha256':h(out/(name+'.txt')),'command':cmd})
for name,accept in [('baseline-synthetic',True),('embedded-NUL-in-extra-record',False),('trailing-truncated-extra-record',False),('zero-context-pointer',False)]:
 src=a.review/(name+'.partial');dst=out/src.name;shutil.copyfile(src,dst);check(name,dst,accept,str(src.resolve()))
base=(a.review/'baseline-synthetic.partial').read_bytes()
for name,data,accept in [
 ('invalid-utf8',base+b'EXTRA bad=\xff\n',False),
 ('malformed-extra-combined-line',base+b'COMBINED_PROGRESS build='+build.encode()+b' hle=\n',False),
 ('unknown-record',base+b'COMBINED_UNKNOWN build='+build.encode()+b'\n',False),
 ('extra-mixed-identity',base+b'COMBINED_PROGRESS build=wrong hle=200 switches=3 submitflip=2 visual=unverified\n',False),
 ('terminated-incomplete-context',base+b'COMBINED_CONTEXT build='+build.encode()+b' same_main=1\n',False),
 ('zero-padded-null',base.replace(b'cpu=0x1234',b'cpu=0x0000000000000000'),False),
 ('crlf-positive',base.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'),True),
]:
 dst=out/(name+'.partial');dst.write_bytes(data);check(name,dst,accept,'synthetic mutation of independent baseline')
# Freeze the result and the tested comparator sources, separate from the NRO package.
for name in ['check_combined_game_log.py','check_combined_game_candidate.py','check_combined_log_controls.py']:shutil.copyfile(root/'scripts'/name,out/name)
(out/'results.json').write_text(json.dumps({'status':'PASS','scope':'synthetic log controls only; no Horizon execution','review_report_sha256':h(a.review/'REPORT.txt'),'build_id':build,'cases':records},indent=2)+'\n',encoding='utf-8');print('STRICT_LOG_CONTROLS_PASS',len(records),'cases; original review positive preserved')
