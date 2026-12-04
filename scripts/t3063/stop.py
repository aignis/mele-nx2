import ctypes,json,time,datetime
from pathlib import Path
k=ctypes.WinDLL('kernel32',use_last_error=True);nt=ctypes.WinDLL('ntdll');k.OpenProcess.restype=ctypes.c_void_p
k.OpenProcess.argtypes=[ctypes.c_uint,ctypes.c_int,ctypes.c_uint];nt.NtSuspendProcess.argtypes=[ctypes.c_void_p];nt.NtResumeProcess.argtypes=[ctypes.c_void_p];k.TerminateProcess.argtypes=[ctypes.c_void_p,ctypes.c_uint];k.CloseHandle.argtypes=[ctypes.c_void_p]
h=k.OpenProcess(0x0801,False,1864);assert h,ctypes.get_last_error()
p=Path('out/t3025/resume2/transfer/receipt.json');deadline=time.monotonic()+75
while time.monotonic()<deadline:
 assert nt.NtSuspendProcess(h)==0
 safe=False
 try:
  d=json.loads(p.read_text());c=d.get('current',{});rows=[json.loads(x) for x in p.with_name('progress.jsonl').read_text().splitlines()]
  recent=bool(rows) and (datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(rows[-1]['time'])).total_seconds()<0.2 and c.get('index')==len(rows) and c.get('status')=='uploading'
  safe=(recent or c.get('status')=='size_verified' or (c.get('status')=='uploading' and 'temporary' not in c)) and len(rows)==d['files_verified'] and sum(x['bytes'] for x in rows)==d['bytes_verified']
  if safe:
   assert k.TerminateProcess(h,0x3063),ctypes.get_last_error()
   Path('out/t3063/stop.json').write_text(json.dumps(dict(pid=1864,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),method='Suspend within 200ms of fsynced checkpoint, before next paced TYPE I/STOR (1s minimum), or at verified/pre-temporary boundary; then terminate',checkpoint_age_seconds=(datetime.datetime.now(datetime.timezone.utc)-datetime.datetime.fromisoformat(rows[-1]['time'])).total_seconds(),current=c,files_verified=d['files_verified'],bytes_verified=d['bytes_verified'],checkpoint=str(p),complete=False),indent=2))
   print('STOPPED_SAFE',d['files_verified'],d['bytes_verified'],c);break
 finally:
  if not safe:nt.NtResumeProcess(h)
 time.sleep(.001)
else:raise RuntimeError('No safe pre-STOR boundary found; client left running')
k.CloseHandle(h)
