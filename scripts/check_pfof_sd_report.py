"""A process exit or completion marker alone never establishes a finished PASS."""
import argparse,hashlib,json,re
from pathlib import Path

def validate(directory,build):
 directory=Path(directory)
 report=(directory/'report.txt').read_text();failures=(directory/'failures.txt').read_text();marker=(directory/'complete.txt').read_text()
 def line(text,pattern):
  rows=re.findall(pattern,text,re.M)
  if len(rows)!=1:raise ValueError('missing/duplicate/malformed record: '+pattern)
  return rows[0]
 line(report,r'^BUILD '+re.escape(build)+r'$')
 line(report,r'^REPORT_VERSION 1$')
 line(report,r'^GUEST_CONTEXT_ABI errors=0 accessor=all_GPR_vector_NZCV_FP fibers=3 callbacks=12 dispatches=24 HLE=24 external=12 reuse=1$')
 line(report,r'^EMITTED_CONTEXT_GATE errors=0 HLE=24 indirect_jump=24 state=15 opposite=16$')
 line(report,r'^EMITTED_OF_GATE errors=0 decisions=72$')
 for record in ['BANK_CLOSED ABI result=0','FP_FIBERS checks=36 failures=0','CALLER_REGISTERS preserved=1 result=0','BANK_CLOSED FPCR_FPSR result=0','SUMMARY build='+build+' ABI=0 FP=0 result=0']:
  line(report,'^'+re.escape(record)+'$')
 if failures!='FAILURE_SUMMARY build='+build+' ABI=0 FP=0 result=0\n':raise ValueError('failure log has errors or wrong identity')
 if re.search(r'FAIL|errors=[1-9]|failures=[1-9]',report):raise ValueError('concrete failure in report')
 obs=re.findall(r'^OBS fiber=([012]) site=(switch|yield|hle|join) cr=([0-9a-f]+) sr=([0-9a-f]+) expected=([0-9a-f]+)/([0-9a-f]+) PASS$',report,re.M)
 if len(obs)!=36:raise ValueError('missing FP observations')
 for who,site,cr,sr,ec,es in obs:
  want={'0':('c00000','10'),'1':('400000','1'),'2':('800000','2')}[who]
  if (cr,sr)!=want or (ec,es)!=want:raise ValueError('wrong FP state')
 distribution={(who,site):sum(row[:2]==(who,site) for row in obs) for who,site in {(r[0],r[1]) for r in obs}}
 expected={('0','switch'):1,('0','yield'):18,('0','join'):1,('1','yield'):4,('1','hle'):4,('2','yield'):4,('2','hle'):4}
 if distribution!=expected:raise ValueError('wrong FP observation coverage')
 line(marker,r'^COMPLETE build='+re.escape(build)+r' run=[0-9]+ ABI=0 FP=0 result=0 reports_closed=1$')
 if not report.rstrip().endswith('SUMMARY build='+build+' ABI=0 FP=0 result=0'):raise ValueError('report not closed at summary')
 return {'status':'PASS','scope':'complete directed bank report; environment must be recorded separately','build_id':build,'files':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in directory.iterdir() if f.is_file()}}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('--build-id',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
 try:
  result=validate(a.directory,a.build_id)
  if a.out:a.out.write_text(json.dumps(result,indent=2)+'\n')
  print('COMPLETE_PFOF_ABI_REPORT_PASS '+a.build_id)
 except (ValueError,OSError) as e:p.exit(1,'INCOMPLETE_OR_FAILED: '+str(e)+'\n')
