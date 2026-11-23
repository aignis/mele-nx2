"""Bounded follow-up on an already guarded ELF; uses existing scheduler quota."""
import argparse,hashlib,json,os,re,signal,subprocess,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--elf',type=Path,required=True);p.add_argument('--image',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--quota',type=int,default=1000);p.add_argument('--seconds',type=int,default=90);p.add_argument('--hle-limit',type=int,default=2000000);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=False)
env=os.environ.copy();env.update(ME1_ENTRY='0x80',ME1_HLE_LIMIT=str(a.hle_limit),ME1_STOP_AT_PLACEHOLDER='1',ME1_SAMPLE_MS='500',ME1_GUEST_IMAGE=str(a.image.resolve()),ME1_YIELD_QUOTA=str(a.quota));cmd=['qemu-aarch64-static','-cpu','max',str(a.elf.resolve())];t=time.monotonic();watchdog=False
with (out/'crt.txt').open('wb') as f:
 proc=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT)
 try:rc=proc.wait(timeout=a.seconds)
 except subprocess.TimeoutExpired:
  watchdog=True;proc.send_signal(signal.SIGINT)
  try:rc=proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill();rc=proc.wait()
text=(out/'crt.txt').read_text(errors='replace');hles=re.findall(r'^HOST_HLE_CALL (\S+).*$',text,re.M)
result={'command':cmd,'env':{k:v for k,v in env.items() if k.startswith('ME1_')},'seconds':time.monotonic()-t,'exit':rc,'watchdog':watchdog,'HLE_logged':len(hles),'last_logged_HLE':hles[-3:],'last_actual_HLE':re.findall(r'^HOST_FLAG_FINAL.*$',text,re.M),'endpoint':text.splitlines()[-12:],'prior_ffad_stop_absent':'HOST_INDIRECT_UNMAPPED rip=0xffad ' not in text,'elf_sha256':hashlib.sha256(a.elf.read_bytes()).hexdigest(),'log_sha256':hashlib.sha256((out/'crt.txt').read_bytes()).hexdigest()}
(out/'results.json').write_text(json.dumps(result,indent=2)+'\n');print('BOUNDED_CRT_QUOTA_RESULT',result,flush=True)
