"""Run actual capture/ring headers; validate binary persistence after SIGKILL."""
from pathlib import Path
import argparse,json,subprocess,struct,os
from decode import decode as full_decode
HERE=Path(__file__).resolve().parent
def decode(path):
 data=path.read_bytes();pos=0;dumps=0;dispatch_rows=event_rows=0
 while pos<len(data):
  end=data.index(b'\n',pos);assert data[pos:end].startswith(b'116 dump hook=');pos=end+1
  for kind in [1,2,3,4]:
   k,size,next_seq,dropped=struct.unpack_from('<4Q',data,pos);pos+=32;assert k==kind
   if kind<=2:assert next_seq>=512
   count=0
   while True:
    tag,length=struct.unpack_from('<2Q',data,pos)
    if tag==kind|0x80000000:
     pos+=32;break
    assert tag==kind and length==size;pos+=16
    row=data[pos:pos+size];assert len(row)==size;pos+=size;count+=1
    serial=struct.unpack_from('<Q',row)[0];assert serial>0
    if kind==1:
     tick=struct.unpack_from('<Q',row,8)[0];assert tick==serial
   if kind<=2:assert count==512
   if kind==1:dispatch_rows+=count
   elif kind==2:event_rows+=count
  dumps+=1
 assert dumps==4
 return dict(dumps=dumps,dispatch_rows=dispatch_rows,event_rows=event_rows,bytes=len(data))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();o=a.out;o.mkdir(parents=True,exist_ok=False)
 result={}
 for mode,flags in [('release',['-O2']),('asan-ubsan',['-O1','-g','-fsanitize=address,undefined','-fno-omit-frame-pointer'])]:
  exe=o/mode;cmd=['g++','-std=c++23','-pthread',*flags,'-I'+str(HERE),'-I/mnt/v/masseffect/me1-sw2/out/t1315-candidate115/source',str(HERE/'check.cpp'),'-o',str(exe)]
  subprocess.run(cmd,check=True)
  path=o/(mode+'.bin')
  if mode=='release':
   p=subprocess.Popen([str(exe),str(path),'hold'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   line=p.stdout.readline();assert line.startswith('PASS'),line;p.kill();_,err=p.communicate();assert not err,err
  else:
   done=subprocess.run([str(exe),str(path)],check=True,capture_output=True,text=True);line=done.stdout;assert not done.stderr,done.stderr
  persisted=decode(path);counts={}
  for row in full_decode(path):
   counts[row['record']]=counts.get(row['record'],0)+1
   if row['record']=='event' and row['action']==99:assert row['resource']['size']==(~row['resource']['offset'])&((1<<64)-1)
  assert counts['dispatch']==2048 and counts['event']==2048
  result[mode]=dict(output=line.strip(),persisted=persisted,decoded=counts);print(line.strip(),flush=True)
 (o/'receipt.json').write_text(json.dumps(dict(status='PASS',checks=result),indent=2)+'\n')
 print('PASS persisted bounded tails and completed fsync survive SIGKILL; ASan/UBSan',flush=True)
if __name__=='__main__':main()
